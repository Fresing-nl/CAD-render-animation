"""What the modules of a rail vehicle say (task 0905a; no Blender). How to write one: ``tasks/0905/TRAIN-API.md``.

A body, what it ends in (a cab, a gangway), its running gear, its couplings, a thing on it, a load: one file (or a few in one file) in
``trains/``, found by its name. No module knows another. Each says how much room it takes; ``train_space.py`` hands out the places, works out
the weight on every axle and says in a sentence what does not fit. ``consist.py`` puts vehicles behind one another.

A **start** is a real sort of vehicle as a set of choices ("container wagon, 60 ft"): a design of its kind; everything in it can be changed.
A **unit** is a ready row of vehicles that stay together (an intercity train, a container wagon of two halves).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Optional

import numpy as np

from . import kit
from .modular import Clash, Frame, Module, Shelf, joined, small
from .spec import Design, Field, Kind, Number, Option, Several, Text, design_of
from .words import SIGNS

KINDS_OF_RAIL = (("rail_loco", "Locomotive", 1), ("rail_wagon", "Goods wagon", 2), ("rail_coach", "Coach or train car", 3), ("rail_metro", "Metro car", 4), ("rail_tram", "Tram", 5))
GROUPS = ("Body", "Lettering", "Running gear", "Ends", "On it", "Load", "Driving")
GAUGES = ((1.435, "Normal, 1435 mm"), (1.0, "Metre, 1000 mm"), (1.067, "Cape, 1067 mm"), (1.52, "Russian, 1520 mm"), (1.668, "Iberian, 1668 mm"), (.75, "Narrow, 750 mm"), (.6, "Field railway, 600 mm"))

# triangles: close, near, light. More is thinned out. The whole vehicle: 300,000, 60,000, 6,000, far 300 (tasks/0885-simple-and-detailed-vehicles.md)
class Most(dict):
    """The limits of every kind of piece; ``full`` = those of the level "Full" (task 0905h): a car one can stand in, a bogie from the pit."""
    full = {"body": 1500000, "head": 420000, "bogie": 200000, "set": 45000, "end": 30000, "thing": 60000}


BUDGET = Most({"body": (90000, 16000, 1700), "head": (50000, 9000, 900), "bogie": (24000, 5000, 320), "set": (5000, 900, 110), "bogies": (9000, 1300, 100), "sets": (2000, 260, 40),
          "beam": (5000, 900, 60), "end": (9000, 1300, 120), "thing": (12000, 1800, 120), "load": (24000, 3200, 260), "stand": (3000, 500, 40),
          "whole": (300000, 60000, 6000)})            # all of it together: a car with two cabs on four bogies came over it with every piece inside its own (``modular.fair``)
FAR = {"body": 60, "head": 48, "bogie": 24, "bogies": 24, "set": 12, "sets": 12, "beam": 0, "end": 24, "thing": 12, "load": 12, "stand": 0}
MANY = 4                                # with more bogies than this they take the plainer limits ``bogies`` and ``sets``

# what switches a lamp of a train. Its lamps are road lamps in shape and light; their function says at which end they are and what colour, so
# that one end shows white and the other red, and both change when the train goes the other way (``consist.lamps``)
LAMPS = {("front", "white"): "low", ("front", "red"): "fogf", ("rear", "white"): "reverse", ("rear", "red"): "stop"}


# --------------------------------------------------------------------------------------------- what a module says
@dataclass(frozen=True)
class Start(Module):
    """A real sort of vehicle: the choices it has when nothing was said. ``usual``: {"body": …, "length": metres over the couplings, …}."""
    kind: str = "rail_wagon"
    usual: dict = field(default_factory=dict)
    tare: float = 0.0                   # its own weight in tonnes as the real one has it; 0 = as the modules add up
    bend: float = 0.0                   # the smallest radius it takes; 0 = as its gear says
    colour: str = "RAL 9010"
    about: str = ""
    offered: bool = False
    source: str = ""
    role = "start"


@dataclass(frozen=True)
class Bay:
    """A place for loads on a body: from ``x0`` back to ``x1`` (metres from the body's middle), what stands there stands at ``z``."""
    x0: float
    x1: float
    z: float
    width: float
    takes: tuple                        # container | flat | vehicle | semi | coil | model
    strict: bool = False                # nothing wider than ``width`` goes in
    pin: float = 0.0                    # x where a trailer's king pin stands when it can; the stand is put under the pin; 0 = none
    high: float = 0.0                   # metres free above ``z`` (the lower one of two decks); 0 = open to the sky


@dataclass(frozen=True)
class Body(Module):
    """What stands on the running gear. Drawn with x = 0 in its middle, z = 0 the top of the rail; ``v.length`` is its own length, without
    heads and couplings."""
    kinds: tuple = ("rail_wagon",)
    length: tuple = (6.0, 30.0, .01, 14.0)      # of the whole vehicle over its couplings: least, most, step, usual
    over: float = 2.8                   # from the coupling's face to the pivot (or the single axle), when nothing was said
    width: Callable = lambda v: 2.8
    floor: Callable = lambda v: 1.2     # the floor's height above the rail
    high: Callable = lambda v: 3.6      # the highest point above the rail, without what stands on it
    clear: Optional[Callable] = None    # the lowest part of it above the running gear; None = it has boxes over the wheels
    room: Callable = lambda v: 0.0      # metres it needs at least from its floor to its highest point (a door, a seat)
    low: Callable = lambda v: 0.0       # metres in its middle that hang lower than the wheels are high
    belly: Callable = lambda v: 0.0     # metres of height free under the floor between the bogies
    roof: Callable = lambda v: ()       # where something can stand on the roof: ((from, to), …) front to back
    stand: Optional[Callable] = None    # the height at which those things stand; None = at the highest point (task 0905b)
    holds: Optional[Callable] = None    # tonnes it holds (ore, oil, grain); None = its load stands in ``bays`` or it has none
    bays: Callable = lambda v: ()
    doors: Callable = lambda v: ()      # ((x, width, the floor's height there), …): the same on both sides
    waist: Callable = lambda v: 1.2     # the height of a two-colour line
    usual: dict = field(default_factory=dict)   # {"gear": "goods", "head": "wall", …}: with this body when the start does not say
    says: tuple = ()                    # what it has a place for: "number", "name" (strips: ``words.strip``), "mark" (the middle of its side: ``Model.logo``)
    zone: int = 1                       # its paint can have a colour beside the cabs' (they are zone 0)
    role = "body"


@dataclass(frozen=True)
class Head(Module):
    """What a body ends in: a cab, a gangway, a nose. x = 0 where it meets the body, it stands out to +x; the rear one is turned."""
    kinds: tuple = ("rail_coach",)
    long: Callable = lambda v: 0.0      # metres it adds
    over: Callable = lambda v: 0.0      # metres something on it stands above the body's roof
    says: tuple = ()                    # as ``Body.says``
    role = "head"


@dataclass(frozen=True)
class Gear(Module):
    """A bogie, or one axle in guides, or the axles in a stiff frame. x = 0 its pivot, z = 0 the rail."""
    kinds: tuple = ("rail_wagon",)
    axles: Callable = lambda v: (.9, -.9)       # x of each axle from the pivot, front to back
    wheel: Callable = lambda v: .46     # radius
    driven: Callable = lambda v: ()     # which axles have a motor (0, 1 …)
    half: Callable = lambda v: 1.6      # half its length over everything
    high: float = 1.0                   # its highest part above the rail
    load: float = 22.5                  # tonnes an axle may carry
    speed: float = 120.0                # km/h
    bend: float = 75.0                  # the smallest radius it takes
    gauges: tuple = (1.435, 1.52, 1.668)
    role = "gear"


@dataclass(frozen=True)
class End(Module):
    """How a vehicle is coupled at one end. x = 0 the coupling's face, the body begins ``reach`` behind it; z = 0 the rail; the rear one is turned."""
    kinds: tuple = ("rail_loco", "rail_wagon", "rail_coach", "rail_metro", "rail_tram")
    joins: tuple = ("screw",)           # the sorts it couples with: two ends join when they have one in common
    height: tuple = (.94, 1.065, 1.05)  # the coupling's height above the rail: least, most, usual
    apart: float = .125                 # how much two may differ in height
    reach: float = .62
    support: str = "own"                # own: a bogie of its own near this end · shared: it stands on a bogie under the coupling, and takes a
    #                                     neighbour's end on it · rests: on the neighbour · carries: on bogies of its own, and a neighbour's end rests on it
    deep: float = 0.0                   # rests, carries: so far beyond the coupling's face the weight comes down in the carrying vehicle (long arms)
    heads: float = 0.0                  # width of a buffer's head, 0 = no buffers; their middles are 1.75 m apart
    bend: float = 0.0                   # the smallest radius it takes
    role = "end"


@dataclass(frozen=True)
class Thing(Module):
    """Something on the vehicle. ``where`` = roof (x = 0 its front, z = 0 the roof) | below (x = 0 its front, z = 0 the rail) | end (x = 0 the
    end's wall, it stands out to +x, z = 0 the rail)."""
    where: str = "roof"
    kinds: tuple = ("rail_loco", "rail_coach", "rail_metro", "rail_tram")
    room: Callable = lambda v: 1.0
    grow: str = ""                      # its own Number that is made to fit when it is automatic
    likes: float = 0.0
    high: Callable = lambda v: .3       # how far it stands above the roof, or hangs below the floor
    most: int = 1
    power: float = 0.0                  # volts it takes from a wire
    usual: dict = field(default_factory=dict)   # its own numbers when nothing was said: {"long": 1.2}
    role = "thing"


@dataclass(frozen=True)
class Load(Module):
    """Something that stands on a wagon. x = 0 its middle, z = 0 what it stands on."""
    size: Callable = lambda v: (6.058, 2.438, 2.591)
    on: str = "container"               # which bays take it
    full: float = 14.0                  # tonnes when nothing was said
    most: float = 30.48
    gap: float = .08                    # metres to the next one
    usual: dict = field(default_factory=dict)   # its own numbers when nothing was said
    role = "load"


@dataclass(frozen=True)
class Shape(Module):
    """A shape every rail vehicle has: ``wheelset``, ``beam`` (over two bogies), ``stand`` (for a trailer's king pin). There is one of each."""
    role = "shape"


@dataclass(frozen=True)
class Unit(Module):
    """A ready row of vehicles that stay together. ``cars(v)`` -> ((start, {choices}, turned), …) front to back."""
    cars: Callable = lambda v: ()
    kind: str = "rail_coach"
    about: str = ""
    role = "unit"


@dataclass(frozen=True)
class Carried:
    """The choice "what stands on it": other vehicles and models of the user, a list of
    ``{"vehicle": <the vehicle's text>}`` or ``{"model": name, "size": [length, width, height], "tonnes": t}``, each also with ``"at"``
    (metres from the wagon's middle, None = in the first place that is free) and ``"turned"``."""
    id: str = "carries"
    label: str = "Vehicles and models on it"
    group: str = "Load"
    options: tuple = ()
    shape: bool = False
    most: int = 24
    sort = "carried"

    def ids(self) -> tuple:
        return ()

    def takes(self, v) -> bool:
        return v is None or isinstance(v, (list, tuple)) and len(v) <= self.most and all(self.wrong(e) == "" for e in v)

    @staticmethod
    def wrong(e) -> str:
        if not isinstance(e, dict) or ("vehicle" in e) == ("model" in e) or set(e) - {"vehicle", "model", "size", "tonnes", "at", "turned"}:
            return "It is no vehicle and no model"
        if not (e.get("at") is None or _number(e["at"], -60, 60)) or e.get("turned", False) not in (True, False):
            return "Its place is not known"
        if "vehicle" in e:
            t = e["vehicle"]
            if isinstance(t, dict) and t.get("trailer"):
                return "Take its trailer off first: each of the two stands on the wagon by itself"
            d = design_of(t) if isinstance(t, dict) and isinstance(t.get("kind"), str) else None
            return "This app does not know the vehicle on it" if d is None else "A rail vehicle does not go on a wagon" if t["kind"].startswith("rail_") else ""
        s = e.get("size")
        ok = isinstance(e["model"], str) and isinstance(s, (list, tuple)) and len(s) == 3 and all(_number(x, .01, 80) for x in s) and _number(e.get("tonnes", 0), 0, 1000)
        return "" if ok else "A model needs its length, width and height in metres, and its weight in tonnes"


def _number(x, lo, hi) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and lo <= x <= hi


# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    "length": "the body's own length, without heads and couplings; a thing that is made to fit: its length", "whole": "the vehicle's length over its couplings",
    "wide": "the body's width", "floor": "the floor's height above the rail", "high": "the roof's height above the rail", "waist": "the height of the line under the windows",
    "gauge": "between the rails", "wheel_r": "the wheels' radius", "axles_x": "gear: where its axles are", "driven": "wheelset, gear: has it a motor",
    "front_x": "body: x of the front pivot from the body's middle", "rear_x": "body: x of the rear one", "gear_half": "half a bogie's length", "gear_high": "how high the running gear reaches",
    "spread": "beam: how far apart the two it stands on are", "low": "metres in the middle between the running gears, less a hand", "fill": "how full, 0 … 1",
    "end": "front or rear (only when the two differ in more than their place: lamps)", "end_z": "the coupling's height", "reach": "from the coupling's face to the body",
    "loaded": "yes or no: does something stand on it", "stand_x": "body: x of the king pin's stand, 0 = none", "stand_z": "stand: the king pin's height above what it stands on",
    "arm": "how far its front end reaches into the neighbour it rests on"}


def _wheels(v, m):
    """Two outward-facing octagons per axle. The flange reaches below the rail."""
    r, y = v.wheel_r + .024, v.gauge / 2 + .0975
    t = np.arange(8) * (np.pi / 4)
    face = kit.part("WHEEL", "wheelrust", np.column_stack((r * np.cos(t), np.full(8, y), r * np.sin(t))),
                    [(0, i + 1, i) for i in range(1, 7)])
    return replace(m, far=[face, face.mirrored()])


def _distance(module):
    """Far is baked from Near. Keep the outline of the running gear, cab and buffers at a distance."""
    draw = module.make

    def make(v):
        m = draw(v)
        if v.close:
            return m
        if module.role == "head":
            # Use the actual aerial's bounds so both cab families keep their own roof height.
            near = m if v.near else draw(v.at("near", v.split))
            for a in near.parts:
                if a.name == "AERIAL":
                    lo, hi = a.V.min(0), a.V.max(0)
                    box = (tuple(hi - lo), tuple((lo + hi) / 2))
                    if v.near:
                        return replace(m, boxes=[*m.boxes, box])
                    return replace(m, parts=[*m.parts, kit.rbox(a.name, a.mat, *box, 0, 0)])
        elif v.near:
            if module.role == "shape":
                return _wheels(v, m)
            if module.role == "gear" and not m.boxes and not m.far:
                return replace(m, boxes=draw(v.at("light", v.split)).boxes)
            if module.role == "end":
                # On low wagons the buffers are the highest part.
                return replace(m, boxes=[((v.reach, .41, .38), (-v.reach / 2, y, v.end_z)) for y in (-.875, .875)])
        return m

    return replace(module, make=make, version=module.version + 1)


class TrainShelf(Shelf):
    def add(self, m):
        if m.role == "gear" and m.id in ("coach", "fast", "regional", "shared"):
            # Far now includes both sides of the passenger bogie.
            m = replace(m, version=m.version + 1)
        elif (m.role, m.id) in (("shape", "wheelset"), ("end", "screw"), ("gear", "electric")) or (
                m.role == "head" and m.id in ("loco_cab", "cab", "cab_tall", "cab_flat", "cab_slope", "cab_fast")):
            m = _distance(m)
        return super().add(m)


SHELF = TrainShelf(("trains", "trains_plain"), FACTS, once=("trains_plain",))        # a module in ``trains`` replaces the plain one with its id
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


def start_of(sp: dict) -> Start:
    return module("start", sp["design"][len("rail_"):])


def body_of(sp: dict) -> Body:
    m = module("body", sp.get("body"))
    return m if m is not None and sp["kind"] in m.kinds else module("body", start_of(sp).usual["body"])


def kinds() -> tuple:
    """The kinds of rail vehicle. Weight 0: a street or a yard never draws one by chance."""
    return tuple(Kind(i, title, "rail", (), 0.0, plates=False) for i, title, _n in KINDS_OF_RAIL)


def designs() -> list:
    out = []
    for s in sorted(modules("start"), key=lambda s: s.id):
        out.append(Design("rail_" + s.id, s.label, s.kind, lambda sp: FRAME.layout(sp).size(), make, version=s.version, weight=s.weight, offered=s.offered, colour=s.colour, about=s.about,
                          zones=lambda sp: sp["kind"] != "rail_wagon" or bool(body_of(sp).gives), waist=lambda sp: FRAME.layout(sp).waist(), couplings=lambda sp: {}, fields=(), frame=FRAME))
    return out


# --------------------------------------------------------------------------------------------- the choices of a rail vehicle
UNDER = (("one", "One at each end"), ("two", "Two at each end, under a beam"), ("four", "Four at each end, under three beams"), ("middle", "One in the middle"), ("middle_two", "Two in the middle, under a beam"))
COUNT = {"one": 1, "two": 2, "four": 4, "middle": 1, "middle_two": 2}
ROLES = (("head", "head"), ("tail", "head"), ("gear", "gear"), ("front", "end"), ("rear", "end"))       # choice -> the role of its modules
WHERE = {"roof": "roof", "below": "below", "front_on": "end", "rear_on": "end"}


@lru_cache(None)
def _options(role: str, kind: str) -> tuple:
    return tuple(Option(m.id, m.label, m.weight) for m in modules(role) if kind in m.kinds)


@lru_cache(None)
def _things(where: str, kind: str) -> tuple:
    return tuple(Option(m.id, m.label, m.weight, m.fields) for m in modules("thing") if m.where == where and kind in m.kinds)


@lru_cache(None)
def _loads() -> tuple:
    return tuple(Option(m.id, m.label, m.weight, (*m.fields, Number("tonnes", "Weight with what is in it", 0.0, m.most, .1, "t", False))) for m in modules("load"))


def usual(sp: dict, name: str):
    """What a choice is when nothing was said: as the start has it – with another body, as that body has it."""
    s, b = start_of(sp), body_of(sp)
    mine = b.id == s.usual["body"]
    if name in s.usual and (mine or name in ("gauge", "front", "rear", "power", "pull", "speed")):
        return s.usual[name]
    return b.usual.get(name)


def _own(sp: dict, name: str, m) -> tuple:
    """The choices of the module chosen for ``name``: "length" -> "body_length"."""
    def lead(f):
        if f.sort != "one":
            return f
        u = usual(sp, f"{name}_{f.id}")
        return replace(f, options=tuple(sorted(f.options, key=lambda o: o.id != u))) if u in f.ids() else f
    return tuple(replace(lead(f), id=f"{name}_{f.id}", group=f.group or ("Body" if name in ("body", "head", "tail") else "Running gear")) for f in m.fields) if m else ()


def chosen(sp: dict, name: str, role: str):
    """The module of a choice: the one named, or the usual one."""
    m = module(role, sp.get(name))
    if m is not None and sp["kind"] in m.kinds:
        return m
    return module(role, usual(sp, name)) or module(role, _options(role, sp["kind"])[0].id)


def fields(sp: dict) -> tuple:
    b = body_of(sp)
    return _fields(sp["design"], sp["kind"], b.id, *(chosen(sp, n, "head").id for n in ("head", "tail")), chosen(sp, "gear", "gear").id)


@lru_cache(4096)
def _fields(design, kind, body, head, tail, gear) -> tuple:
    sp = {"design": design, "kind": kind, "body": body}
    b = module("body", body)

    def one(i, label, options, group, shape=True):
        u = usual(sp, i)
        return Field(i, label, tuple(sorted((o if isinstance(o, Option) else Option(*o) for o in options), key=lambda o: o.id != u)), shape, group)

    def some(i, label, options, group):
        return Several(i, label, options, True, group)
    lo, hi, step, _u = b.length
    out = [one("body", "Body", _options("body", kind), "Body"), Number("length", "Length over the couplings", lo, hi, step, "m", True, "Body"), *_own(sp, "body", b),
           one("head", "Front end", _options("head", kind), "Body"), *_own(sp, "head", module("head", head)), one("tail", "Rear end", _options("head", kind), "Body"), *_own(sp, "tail", module("head", tail)),
           one("gear", "Bogies or axles", _options("gear", kind), "Running gear"), *_own(sp, "gear", module("gear", gear)), one("under", "How many", UNDER, "Running gear"),
           Number("pivots", "From pivot to pivot", 1.2, 40.0, .01, "m", True, "Running gear"), Number("shift", "Pivots towards the front", -4.0, 4.0, .01, "m", True, "Running gear"),
           one("gauge", "Track", tuple(Option(str(round(g * 1000)), t) for g, t in GAUGES), "Running gear"),
           one("front", "Coupling at the front", _options("end", kind), "Ends"), one("rear", "Coupling at the rear", _options("end", kind), "Ends"),
           some("front_on", "At the front", _things("end", kind), "Ends"), some("rear_on", "At the rear", _things("end", kind), "Ends"),
           some("roof", "On the roof", _things("roof", kind), "On it"), some("below", "Under the floor", _things("below", kind), "On it")]
    if b.holds is not None:
        out.append(Number("load", "Load", 0.0, 400.0, .5, "t", True, "Load"))
    elif "bays" in b.gives:
        out += [Several("loads", "Load", _loads(), True, "Load"), Carried()]
    g = module("gear", gear)
    if any(f.id == "motor" for f in g.fields) or any(True for _k in g.driven(_Any())):
        out += [Number("power", "Power", 0.0, 12000.0, 10.0, "kW", False, "Driving"), Number("pull", "Pull at the start", 0.0, 900.0, 1.0, "kN", False, "Driving")]
    says = {q for m in (b, module("head", head), module("head", tail)) for q in m.says}
    out[1:1] = [replace(f, options=tuple(sorted(f.options, key=lambda o: o.id != usual(sp, f.id)))) if usual(sp, f.id) in f.ids() else f for f in LETTERING if f.id in says or f.id == "word" and "mark" in says]
    return (*out, Number("speed", "Fastest", 5.0, 400.0, 5.0, "km/h", False, "Driving"))


# what stands on it (0905b): a module that draws a place for one names it in ``says``; how it is drawn: ``words.py``, ``blender/vehicle_marks.py``
LETTERING = (Text("number", "Number", 20, "Lettering", SIGNS), Text("name", "Name", 20, "Lettering", SIGNS),
             Field("mark", "On the side", (Option("fr", "Fr emblem"), Option("logo", "Own logo"), Option("word", "A word"), Option("none", "Nothing")), False, "Lettering"),
             Text("word", "The word", 24, "Lettering"))


class _Any:
    """Values that answer everything: only to see whether a gear has motors at all."""
    def __getattr__(self, name):
        return 0


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole vehicle as one model."""
    lay = FRAME.layout(sp)
    return joined(lay.pieces(), lay.axle_list(), level, split, BUDGET)


class TrainFrame(Frame):
    shelf = SHELF
    sprays = False
    limits = (BUDGET, FAR)
    order = ("front_on", "rear_on", "roof", "below", "load", "loads", "speed", "power", "pull", "shift", "pivots", "length", "under", "tail", "head", "rear", "front", "gear", "gauge", "body")
    lead = ("body", "gear", "head", "tail", "front", "rear")
    prefixes = ("body", "head", "tail", "gear")

    def full(self, sp) -> bool:
        """The cars one can stand in: their body has an inside of its own at "Full" (task 0905h)."""
        return body_of(sp).full

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        from .train_space import Layout
        return Layout(sp)

    def layout(self, sp):
        return super().layout({k: v for k, v in sp.items() if k != "train"} if "train" in sp else sp)       # (its own: the others of its train change nothing on it)

    def problems(self, sp) -> list:
        if "train" in sp:                                                                 # the whole train of the page, task 0905g
            from . import train_row
            return train_row.faults(sp)
        return super().problems(sp)

    def faults(self, sp) -> list:
        return list(self.layout(sp).clashes)

    def title(self, sp) -> str:
        s, b = start_of(sp), body_of(sp)
        more = [] if b.id == s.usual["body"] else [small(b.label)]
        n = self.layout(sp).length
        return ", ".join([s.label, *more, *([f"{n:.2f} m"] if sp.get("length") is not None else [])])

    def unlike(self, sp, name, a, b) -> float:
        x, y = (module(dict(ROLES).get(name, name), i) for i in (a, b))
        if x is None or y is None:
            return 0.0
        if name in ("front", "rear"):                                 # a coupling that stands on the same thing first
            return (x.support != y.support) * 4 + (not set(x.joins) & set(y.joins)) + abs(x.reach - y.reach)
        if name == "gear":
            v = _Any()
            try:
                return abs(len(x.axles(v)) - len(y.axles(v))) + (bool(x.driven(v)) != bool(y.driven(v))) * 3
            except TypeError:
                return 2.0
        return len(set(x.gives) ^ set(y.gives))

    def change(self, sp, choices) -> tuple:
        if choices.get("trailer") is not None:
            raise ValueError("A rail vehicle pulls no trailer: put the vehicles behind one another in a train")
        c = choices.get("carries")
        if isinstance(c, (list, tuple)):
            wrong = next((w for w in map(Carried.wrong, c) if w), "") or (f"At most {Carried.most} vehicles and models on one wagon" if len(c) > Carried.most else "")
            if wrong:
                raise ValueError(wrong)
        return super().change(sp, choices)

    def _lost(self, sp, t, choices, other) -> list:
        """(What stood on it is no word of a list: said by itself.)"""
        c = sp.get("carries")
        out = super()._lost({n: v for n, v in sp.items() if n != "carries"} if c else sp, t, choices, other)
        return [*out, "What stood on it went: this one has no place for it"] if c and "carries" not in choices and self.field(t, "carries") is None else out

    def _ways(self, sp, name, why, keep, fresh) -> list:
        f = self.field(sp, name)
        if name == "body" and f is not None and sp.get(name) is not None and f.takes(sp[name]):
            return []                                                 # a length or a bogie never makes another vehicle of it: that is refused
        if name == "carries":
            v = sp.get(name)
            if name in keep or not v:
                return []
            return [([*v[:k], *v[k + 1:]] or None, f"What stood on it went: {small(why)}") for k in range(len(v) - 1, -1, -1)] if isinstance(v, (list, tuple)) else [(None, why)]
        if name in ("loads", *WHERE):                                 # (the base looks for their modules under "thing")
            f, v = self.field(sp, name), sp.get(name)
            if f is None or v is None or not f.takes(v):
                return super()._ways(sp, name, why, keep, fresh) if f is not None and v is not None else []
            from .modular import entry
            now = [entry(e) for e in v]
            stay = fresh.get(name, () if name not in keep else [json.dumps(e) for e in now])
            role = "load" if name == "loads" else "thing"
            out = []
            for k in range(len(now) - 1, -1, -1):
                if json.dumps(now[k]) in stay:
                    continue
                m = module(role, now[k][0])
                if now[k][1].get("tonnes") is not None:
                    less = {n: x for n, x in now[k][1].items() if n != "tonnes"}
                    out.append(([*v[:k], [now[k][0], less] if less else now[k][0], *v[k + 1:]], f"{m.label}: not {now[k][1]['tonnes']:g} t any more: {small(why)}"))
                out.append(([*v[:k], *v[k + 1:]], f"{m.label} went: {small(why)}"))
            return out
        return super()._ways(sp, name, why, keep, fresh)

    def _order(self, sp) -> list:
        return [n for n in super()._order(sp) if n not in ("trailer", "carries")] + ["carries"]


FRAME = TrainFrame()
_RAW: dict = {}                                                       # start -> what its modules weigh (train_space)


def _clear():
    for f in (_options, _things, _loads, _fields):
        f.cache_clear()
    _RAW.clear()
    FRAME.forget()


SHELF.changed.append(_clear)
__all__ = ["Bay", "Body", "Clash", "End", "Field", "Gear", "Head", "Load", "Number", "Option", "Shape", "Start", "Thing", "Unit"]
