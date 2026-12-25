"""A truck put together from modules (task 0883a; no Blender). How to write one: ``tasks/0883/TRUCK-API.md``.

A **module** is a cab, an axle set, a thing on the frame, a body or a crane: one file (or a few in one file) in ``cabs/``, ``chassis/``,
``extras/``, ``bodies/`` or ``cranes/`` with a line ``MODULE = …`` or ``MODULES = (…)``, found by its name. No module knows another. Each says how
much room it takes and where; ``truck_space.py`` hands out the places and says in a sentence what does not fit.

A module draws itself in **its own coordinates** from the values it asked for (``Values``) and nothing else, so equal values are one shape:
trucks that share a cab, a wheel or a body share its mesh. ``pieces(sp)`` = the shapes of a truck and where each stands.

``FRAME`` answers ``spec.py`` for the designs put together this way: what can be chosen, what fits, what gives way.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
import re
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Optional

import numpy as np

from . import kit
from .spec import Design, Field, Number, Option, Several, entry

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDERS = ("chassis", "extras", "bodies", "cranes", "cabs", "cabs_first")    # a cab in ``cabs`` replaces the first one of the same id
_LINE = re.compile(r"^MODULES?\s*[:=]", re.M)

SIZES = (("short_day", "Short day cab"), ("day", "Day cab"), ("sleeper", "Sleeper cab"), ("high", "High-roof sleeper cab"),
         ("extra_high", "Extra-high sleeper cab"), ("crew", "Crew cab"))
GROUPS = ("Cab", "Axles and length", "On the frame", "Body", "Crane", "Things", "Wheels", "Condition")

# triangles near and light (metres of detail are the module's own business; more than this is thinned out)
BUDGET = {"cab": (120000, 2400), "wheel": (10000, 160), "body": (80000, 1000), "crane": (60000, 500), "thing": (20000, 90),
          "axle": (12000, 130), "rails": (8000, 60)}
FAR = {"cab": 76, "wheel": 22, "wheels": 12, "body": 44, "crane": 24, "thing": 12, "axle": 0, "rails": 12}


# --------------------------------------------------------------------------------------------- what a module says
@dataclass(frozen=True)
class Module:
    id: str                             # never changes: saved projects name it
    label: str
    make: Optional[Callable] = None     # make(v) -> kit.Model, in the module's own coordinates
    version: int = 1                    # raise it when the shape gets better: trucks that stand somewhere keep the old one
    weight: float = 1.0                 # how often it is seen; 0 = never at random
    asks: tuple = ()                    # what of the truck its shape depends on (``FACTS``)
    fields: tuple = ()                  # choices of its own: ``v.length``; on the truck ``body_length``
    needs: tuple = ()                   # what must be there: ((tag, "why not, in a sentence"), …)
    gives: tuple = ()                   # the tags it brings
    mass: object = 0.0                  # tonnes, or mass(v)
    role = "thing"


@dataclass(frozen=True)
class Mount:
    """A place on the cab: its middle, which way is out, half its width across and half its other size (along the roof, or upright)."""
    at: tuple
    look: tuple = (0.0, 0.0, 1.0)
    half: float = .9
    deep: float = .3


@dataclass(frozen=True)
class Seam:
    """Where a cab ends (metres; front axle x = 0, road z = 0). ``frame`` = the frame's upper edge it was drawn on."""
    back: float                         # its back wall
    roof: float
    front: float
    width: float
    frame: float
    under: float = 1.0                  # its lower edge above the frame
    side: float = -.90                  # from here back the frame's sides are free
    mounts: dict = field(default_factory=dict)      # roof_front, roof_rear, screen, bumper, grille, door, back -> Mount


@dataclass(frozen=True)
class Cab(Module):
    """A cab type = a design of the kind "truck". ``seam(v)`` -> Seam."""
    seam: Callable = None
    sizes: tuple = ("day",)             # of SIZES; the first = what a new one has
    bonnets: tuple = ()                 # ("short", "long")
    tyre: tuple = (.36, .56)            # the smallest and the largest tyre radius under its arches
    lift: tuple = (-.10, .12)           # how far the frame may stand below and above ``Seam.frame``
    usual: dict = field(default_factory=dict)       # what a new one has: {"axles": "4x2", "left": ("tank",), …}
    tonnes: float = 0.0                 # heavier than a day cab
    offered: bool = False
    colour: str = "RAL 9010"
    about: str = ""
    often: float = 1.0                  # how often this type is seen
    waist: Callable = lambda v: 1.2     # the height of a two-colour line
    role = "cab"


@dataclass(frozen=True)
class Axles(Module):
    """An axle set. ``front`` = the steered axles from the first back; ``rear`` = ((x from the first driven rear axle, driven, steered,
    twin, lifts), …)."""
    front: tuple = (0.0,)
    front_driven: bool = False
    rear: tuple = ((0.0, True, False, True, False),)
    wheelbase: tuple = (3.4, 6.7)       # first front axle to first driven rear axle: rigid trucks
    tractor: tuple = ()                 # the same for a truck with a fifth wheel; () = there is none
    overhang: tuple = (.80, .55, 3.75)  # behind the last axle: least, most as a share of the wheelbase, most
    kerb: tuple = (4.7, 2.0)            # tonnes on the front and the rear axles, cab and frame without a body
    rated: float = 20.5                 # tonnes it is built for (above the law's: only with a permit)
    source: str = ""
    role = "axles"

    @property
    def count(self) -> int:
        return len(self.front) + len(self.rear)


@dataclass(frozen=True)
class Thing(Module):
    """Something on the frame, behind the cab, at the rear or on the cab."""
    where: str = "side"                 # side (left or right) | under | behind | rear | roof | front | door
    room: Callable = lambda v: 0.0      # metres it takes along the frame (side, under, behind)
    grow: str = ""                      # its own Number that is made to fit when it is automatic
    likes: float = 0.0                  # … up to this
    fills: bool = False                 # along the whole free side, over the other things (skirts, side guard): v.length says how long
    slots: tuple = ()                   # at the rear: what it takes – "low" (under the frame), "middle", "floor" (the body's edge), "lamps"
    mount: str = ""                     # on the cab: which mount
    area: Callable = lambda v: ((-.3, .3, -.15, .15),)      # … and which part of it: across from, to, along from, to (metres from the middle)
    high: Callable = lambda v: 0.0      # how far it stands above the frame (behind), above its mount (roof)
    most: int = 1                       # how many of it in one list
    role = "thing"


@dataclass(frozen=True)
class Body(Module):
    """What stands on the frame. ``length``: least, most, step, usual – None = none (a fifth wheel). x = 0 its front wall, z = 0 the frame."""
    length: Optional[tuple] = (3.0, 9.6, .05, 6.2)
    high: Callable = lambda v: 1.0      # above the frame
    width: Callable = lambda v: 2.55
    conditioned: bool = False           # refrigerated: 2.60 m
    least: Callable = lambda v: 2.0     # tonnes it must be able to carry to make sense
    usual: dict = field(default_factory=dict)       # {"left": ("side_guard",), …}: on every truck with this body
    couplings: Callable = lambda v: {}  # {"fifth_wheel": (x, y, z)} in its own coordinates
    role = "body"


@dataclass(frozen=True)
class Crane(Module):
    """A loader crane. ``places``: behind_cab, middle, rear. x = 0 its front, z = 0 the frame."""
    places: tuple = ("behind_cab", "middle", "rear")     # (in the middle: between two beds)
    room: Callable = lambda v: .8       # metres along the frame
    high: Callable = lambda v: 2.4      # above the frame, as it stands (folded or at work)
    width: Callable = lambda v: 2.5
    axles: Callable = lambda v: 2       # the least number of axles
    role = "crane"


@dataclass(frozen=True)
class Shape(Module):
    """A shape every truck has: ``rails``, ``axle``, ``wheel``. There is one of each."""
    role = "shape"


# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    "frame_z": "the frame's upper edge above the road", "axle_z": "the wheels' middle above the road", "tyre_r": "the tyre's outer radius",
    "tyre_w": "its width", "rim_r": "the rim's radius", "rim": "the rim's style", "tread": "the tyre's tread", "cab_back": "x of the cab's back wall",
    "cab_roof": "the cab's height above the road", "cab_width": "the cab's width", "cab_size": "short_day … crew", "doors": "closed or driver",
    "length": "how long to make it (things that fill a side; the rails)", "gap": "metres between the cab's back and the body or the fifth wheel",
    "front": "rails: how far they reach before the front axle", "axles_x": "rails: where the axles are", "driven": "axle, wheel: is it driven",
    "steered": "axle, wheel: is it steered", "twin": "axle, wheel: twin tyres", "springs": "air or steel", "track": "axle: the middle of the outer wheel",
    "to_axle": "axle: metres to what drives it", "wide": "how wide the body is", "bed": "the body's length", "load": "tonnes on it", "low": "how low the frame's things may hang"}


class Values:
    """What a module draws from: its own choices and what it asked for, and ``near`` / ``split`` / ``level``. Asking for more is an error, so
    that equal values always mean one shape."""
    def __init__(self, module: Module, got: dict):
        self.__dict__.update(got)
        self._module, self._got = module, got
        self.level, self.split, self.near = "near", False, True

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        raise AttributeError(f"module '{self._module.id}': it did not ask for '{name}' (asks={self._module.asks})")

    def key(self) -> str:
        return json.dumps(self._got, sort_keys=True, separators=(",", ":"))

    def at(self, level, split) -> "Values":
        v = Values(self._module, self._got)
        v.level, v.split, v.near = level, split, level == "near"
        return v


def _plain(x):
    return round(float(x), 4) if isinstance(x, (float, np.floating)) else tuple(_plain(i) for i in x) if isinstance(x, (list, tuple)) else x


def values(m: Module, own: dict, facts: dict) -> Values:
    return Values(m, {**{n: _plain(facts[n]) for n in m.asks if n in facts}, **{f.id: _plain(own.get(f.id, first(f))) for f in m.fields}, **({"side": facts["side"]} if "side" in facts else {})})


def first(f):
    """What a choice is when nothing was said: the first of a list; automatic."""
    return f.options[0].id if f.sort == "one" else None


# --------------------------------------------------------------------------------------------- the modules there are
_ALL: dict = {}                         # role -> {id: module}
_PATHS: dict = {}


def add(m: Module, folder: str = "") -> Module:
    """Take a module in; a used id is refused. (Tests add their own.)"""
    got = _ALL.setdefault(m.role, {})
    if m.id in got:
        raise ValueError(f"{m.role} '{m.id}' is there already")
    bad = [a for a in m.asks if a not in FACTS]
    if bad:
        raise ValueError(f"{m.role} '{m.id}' asks for '{bad[0]}': there is no such fact")
    if {f.id for f in m.fields} & (set(m.asks) | {"side", "near", "split", "level"}):
        raise ValueError(f"{m.role} '{m.id}': a choice of its own has the name of a fact")
    got[m.id] = m
    _clear()
    return m


def drop(role: str, i: str) -> None:
    _ALL.get(role, {}).pop(i, None)
    _clear()


def _clear():
    for f in (_options, _things, _fixed, _of_body, _of_crane):
        f.cache_clear()
    from . import truck_space
    truck_space.forget()


def files() -> list:
    """(folder, file) of every module file, in name order."""
    out = []
    for folder in FOLDERS:
        path = os.path.join(HERE, folder)
        for f in sorted(os.listdir(path)) if os.path.isdir(path) else ():
            if f.endswith(".py") and not f.startswith("_"):
                with open(os.path.join(path, f), encoding="utf-8") as h:
                    if _LINE.search(h.read()):
                        out.append((folder, f[:-3]))
    return out


def load() -> None:
    """Find the modules (once, when the package is read)."""
    for folder, name in files():
        mod = importlib.import_module(f"{__package__}.{folder}.{name}")
        for m in getattr(mod, "MODULES", None) or (mod.MODULE,):
            if folder == "cabs_first" and m.id in _ALL.get("cab", {}):
                continue                                                # made again by now
            add(m, folder)


def module(role: str, i: str) -> Optional[Module]:
    return _ALL.get(role, {}).get(i)


def modules(role: str) -> list:
    """All of a role, the most common first."""
    return sorted(_ALL.get(role, {}).values(), key=lambda m: (-m.weight, m.id))


def cab_of(sp: dict) -> Cab:
    return module("cab", sp["design"][len("truck_"):])


def designs() -> list:
    """The cabs as designs of the kind "truck"."""
    from . import truck_space as TS
    out = []
    for c in sorted(_ALL.get("cab", {}).values(), key=lambda c: c.id):
        out.append(Design("truck_" + c.id, c.label, "truck", TS.size, make, version=c.version, weight=c.often, offered=c.offered, colour=c.colour, about=c.about,
                          zones=lambda sp: "fifth" not in body_of(sp).gives, waist=lambda sp, c=c: TS.waist(sp, c), couplings=TS.couplings, fields=(), frame=FRAME))
    return out


# --------------------------------------------------------------------------------------------- the choices of a truck
TYRES = {  # id: (label, outer radius, width, rim radius, for): r = rim / 2 + width x its series (ETRTO: 315/80 R 22.5 = 22.5 in rim, 315 mm wide, 80 % high)
    "315/70R22.5": (.5063, .315, .2858), "315/80R22.5": (.5378, .315, .2858), "295/80R22.5": (.5218, .295, .2858), "295/60R22.5": (.4628, .295, .2858),
    "385/65R22.5": (.5360, .385, .2858), "385/55R22.5": (.4975, .385, .2858), "285/70R19.5": (.4472, .285, .2477), "245/70R17.5": (.3938, .245, .2223)}
RIMS = (("steel", "Steel, painted"), ("alloy", "Aluminium"), ("cover", "Smooth covers"), ("site", "Building site"), ("old", "Old, large holes"))


@lru_cache(None)
def _options(role: str, prefix: str = "") -> tuple:
    return tuple(Option(m.id, m.label, m.weight) for m in modules(role))


@lru_cache(None)
def _things(where: str) -> tuple:
    return tuple(Option(m.id, m.label, m.weight, m.fields) for m in modules("thing") if m.where == where)


@lru_cache(None)
def _fixed(cab_id: str) -> tuple:
    """The choices that do not depend on others, the cab's usual one first."""
    c = module("cab", cab_id)

    def one(i, label, options, group, shape=True):
        opts = [o if isinstance(o, Option) else Option(*o) for o in options]
        lead = c.usual.get(i)
        return Field(i, label, tuple(sorted(opts, key=lambda o: o.id != lead)), shape, group)

    def some(i, label, where, group):
        return Several(i, label, _things(where), True, group)
    names = dict(SIZES)
    head = [one("cab", "Cab", [(s, names[s]) for s in c.sizes], "Cab")]
    if c.bonnets:
        head.append(one("bonnet", "Bonnet", [(b, {"short": "Short", "long": "Long"}[b]) for b in c.bonnets], "Cab"))
    head += [replace(f, id="cab_" + f.id, group="Cab") for f in c.fields]
    frame = [one("axles", "Axles", _options("axles"), "Axles and length"),
             Number("wheelbase", "Wheelbase", 2.8, 7.0, .05, "m", True, "Axles and length"),
             Number("overhang", "Frame behind the last axle", .7, 4.0, .05, "m", True, "Axles and length"),
             one("height", "Frame height", (("normal", "Normal", 6), ("low", "Low", 2), ("high", "High", 2)), "Axles and length"),
             one("springs", "Springs", (("air", "Air", 5), ("steel", "Steel", 2)), "Axles and length"),
             Number("load", "Load", 0.0, 30.0, .5, "t", False, "Axles and length"),
             one("permit", "Wide or long load", (("no", "No", 1), ("yes", "Yes, with a permit", 0)), "Axles and length")]
    on = [some("left", "On the left", "side", "On the frame"), some("right", "On the right", "side", "On the frame"),
          some("behind", "Behind the cab", "behind", "On the frame"), some("rear", "At the rear", "rear", "On the frame")]
    body = [one("body", "Body", _options("body"), "Body")]
    crane = [one("crane", "Crane", (("none", "None", 9), *_options("crane")), "Crane")]
    things = [some("roof", "On the roof", "roof", "Things"), some("front", "At the front", "front", "Things"), some("side", "On the cab's sides", "door", "Things")]
    wheels = [one("tyre", "Tyres", [(t, t) for t in TYRES], "Wheels"), one("tread", "Tread", (("road", "Road"), ("site", "Building site", .3)), "Wheels"),
              one("rim", "Rims", RIMS, "Wheels"), one("twins", "Rear tyres", (("twin", "Twin", 9), ("single", "Single", .3), ("wide", "Wide single", .6)), "Wheels")]
    last = [one("doors", "Doors", (("closed", "Closed", 1), ("driver", "Driver's door open", 0)), "Condition")]
    return tuple(head), tuple(frame), tuple(on), tuple(body), tuple(crane), tuple(things), tuple(wheels), tuple(last)


def body_of(sp: dict) -> Body:
    m = module("body", sp.get("body") if isinstance(sp.get("body"), str) else "")
    return m or modules("body")[0]


def crane_of(sp: dict) -> Optional[Crane]:
    return module("crane", sp.get("crane") if isinstance(sp.get("crane"), str) else "")


@lru_cache(None)
def _of_body(i: str) -> tuple:
    m = module("body", i)
    out = [replace(f, id="body_" + f.id, group="Body") for f in m.fields]
    if m.length:
        out.insert(0, Number("body_length", "Body length", m.length[0], m.length[1], m.length[2], "m", True, "Body"))
    return tuple(out)


@lru_cache(None)
def _of_crane(i: str) -> tuple:
    m = module("crane", i)
    names = {"behind_cab": "Behind the cab", "middle": "In the middle", "rear": "At the rear"}
    return (Field("crane_at", "Where", tuple(Option(p, names[p], 1) for p in m.places), True, "Crane"), *(replace(f, id="crane_" + f.id, group="Crane") for f in m.fields))


def fields(sp: dict) -> tuple:
    head, frame, on, body, crane, things, wheels, last = _fixed(sp["design"][len("truck_"):])
    c = crane_of(sp)
    return (*head, *frame, *on, *body, *_of_body(body_of(sp).id), *crane, *(_of_crane(c.id) if c else ()), *things, *wheels, *last)


# --------------------------------------------------------------------------------------------- the shapes of a truck
@dataclass
class Piece:
    """One shape and where it stands: ``turn`` = (1, 1), (-1, -1) = turned half round, (1, -1) = the other side. ``node`` = what its parts
    called "body" move with (a wheel)."""
    module: Module
    v: Values
    at: tuple
    turn: tuple = (1, 1)
    node: str = "body"
    kind: str = ""
    count: int = 1                      # only the far wheels: how many axles one block shows

    @property
    def key(self) -> str:
        return f"{self.kind}/{self.module.id}.{self.module.version} {self.v.key()}"

    @property
    def matrix(self) -> np.ndarray:
        M = np.diag([self.turn[0], self.turn[1], 1.0, 1.0])
        M[:3, 3] = self.at
        return M


def model_of(p: Piece, level: str = "near", split: bool = False) -> kit.Model:
    """The module's shape in its own coordinates, thinned to its budget."""
    with kit.at_level(level):
        m = p.module.make(p.v.at(level, split))
        most = BUDGET[p.kind][level != "near"]
        m.parts = kit.within(m.parts, most) if level == "near" else kit.within(kit.light_only(m.parts), most)
    return m


def swapped(name: str) -> str:
    return name[:-2] + {".L": ".R", ".R": ".L"}[name[-2:]] if name[-2:] in (".L", ".R") else name


def placed(m: kit.Model, p: Piece) -> kit.Model:
    """The model where the piece stands on the truck."""
    R, t = np.diag([*p.turn, 1.0]), np.array(p.at, float)

    def pt(a, move=True):
        return tuple((R @ np.asarray(a, float) + (t if move else 0)).tolist())
    flip = p.turn[0] * p.turn[1] < 0
    out = replace(m, parts=[], far=[])
    for q in m.parts:
        r = q.moved(R, t, node=p.node if q.node == "body" else q.node)
        if flip and r.lamp:
            a, _, b = r.lamp.rpartition(":")
            r.lamp = f"{swapped(a)}:{b}"
        out.parts.append(r)
    out.far = [q.moved(R, t) for q in m.far]
    out.lamps = [replace(q, name=swapped(q.name) if flip else q.name, at=pt(q.at), aim=pt(q.aim, False), function=_other(q.function) if flip else q.function) for q in m.lamps]
    out.boxes = [(s, pt(a)) for s, a in m.boxes]
    out.doors = {k: replace(d, pivot=pt(d.pivot)) for k, d in m.doors.items()}
    out.logo = [(s * p.turn[1], x * p.turn[0] + p.at[0], z + p.at[2], w, h, y) for s, x, z, w, h, y in m.logo]
    out.steer = (pt(m.steer[0]), pt(m.steer[1], False)) if m.steer else ()
    out.axles = []
    return out


def _other(fn: str) -> str:
    return {"left": "right", "right": "left"}.get(fn, fn)


def pieces(sp: dict) -> list:
    from . import truck_space as TS
    return TS.layout(sp).pieces()


def unique(lamps) -> list:
    """The lamps of several pieces in one list: a second one of a name gets a number."""
    seen, out = {}, []
    for p in lamps:
        n = seen[p.name] = seen.get(p.name, 0) + 1
        stem, side = (p.name[:-2], p.name[-2:]) if p.name[-2:] in (".L", ".R") else (p.name, "")
        out.append(p if n == 1 else replace(p, name=f"{stem}_n{n}{side}"))
    return out


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole truck as one model: for tests and tools; the scene shows its pieces (``blender/vehicles.py``)."""
    from . import truck_space as TS
    lay = TS.layout(sp)
    out = kit.Model([], None, axles=lay.axle_list())
    for p in lay.pieces():
        m = placed(model_of(p, level, split), p)
        names = {q.name for q in out.lamps}
        new = {q.name: r.name for q, r in zip(m.lamps, unique([*out.lamps, *m.lamps])[len(out.lamps):])} if names else {}
        for q in m.parts:
            a, _, b = q.lamp.rpartition(":")
            if a in new:
                q.lamp = f"{new[a]}:{b}"
        out.lamps += [replace(q, name=new.get(q.name, q.name)) for q in m.lamps]
        out.parts += m.parts
        out.doors.update(m.doors)
        out.logo += m.logo
        out.boxes += m.boxes
        out.far += m.far
        if p.kind == "cab":
            out.skin, out.steer = m.skin, m.steer
    return out


# --------------------------------------------------------------------------------------------- what spec.py asks
class Frame:
    """The answers for a vehicle put together from modules."""
    fields = staticmethod(fields)

    def value(self, sp, name):
        from . import truck_space as TS
        return TS.layout(sp).value(name)

    def why_not(self, sp, name, option) -> str:
        from . import truck_space as TS
        return TS.why_not(sp, name, option)

    def problems(self, sp) -> list:
        from . import truck_space as TS
        return [c.text for c in TS.layout(sp).clashes]

    def change(self, sp, choices) -> tuple:
        from . import truck_space as TS
        return TS.change(sp, choices)

    def read(self, sp) -> dict:
        """Every choice has a value: what a text does not say is as on a new truck."""
        out = dict(sp)
        for f in fields(out):
            if out.get(f.id) is None:
                out[f.id] = first(f)
        return out

    def random(self, sp, seed, held) -> dict:
        from . import truck_space as TS
        return TS.random(sp, seed, held)

    def title(self, sp) -> str:
        c = cab_of(sp)
        more = [next((o.label for o in f.options if o.id == sp.get(f.id)), "") for f in fields(sp) if f.sort == "one" and f.id in ("cab", "axles", "body", "crane") and sp.get(f.id) != "none"]
        return ", ".join([c.label] + [m if m[:1].isdigit() else m[:1].lower() + m[1:] for m in more if m])

    def version(self, sp):
        """1, or which modules are newer than their first shape: "box.2 long_round.3"."""
        from . import truck_space as TS
        try:
            got = sorted({f"{p.module.id}.{p.module.version}" for p in TS.layout(sp).pieces() if p.module.version > 1})
        except Exception:       # noqa: BLE001 – choices that do not go together: said elsewhere
            return 1
        return " ".join(got) or 1


FRAME = Frame()


def piece_file(p: Piece, split: bool, code: int) -> str:
    h = hashlib.sha256(f"{code}|{int(split)}|{p.key}".encode()).hexdigest()[:16]
    return f"truck_{p.kind}_{p.module.id}_{h}.npz"




__all__ = ["Axles", "Body", "Cab", "Crane", "Field", "Mount", "Number", "Option", "Seam", "Several", "Shape", "Thing", "entry"]
