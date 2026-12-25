"""What the modules of a van say (task 0887a; no Blender). How to write one: ``tasks/0887/VAN-API.md``.

A van is put together like a truck: modules found by their name, places handed out by ``van_space.py``, sentences for what does not fit. What
holds for every vehicle is in ``modular.py``; ``Body``, ``Mount`` and ``Shape`` are the truck's (``truck_frame.py``).

Two things differ. A van's **length and height are steps as sold**, never a free number: ``Van.steps`` and ``Van.roofs``. And a van has an
**inside**: two walls, a floor between them, wheel boxes, doors that must stay free.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Optional

from . import kit, truck_frame as TF
from .modular import Frame, Module, Shelf, joined, small
from .spec import Design, Field, Number, Option, Several
from .truck_frame import Body, Mount, Shape                                        # noqa: F401 - the modules take them from here

FORMS = (("closed", "Closed van"), ("crew", "Crew van"), ("half", "Half glazed"), ("glazed", "Glazed all round"),
         ("chassis", "Chassis cab"), ("chassis_crew", "Chassis with crew cab"), ("platform", "Platform cab"))
OPEN = ("chassis", "chassis_crew", "platform")          # behind the cab stands a body of its own
VANS = tuple(i for i, _l in FORMS if i not in OPEN)
ROOFS = (("low", "Low roof"), ("medium", "Medium roof"), ("high", "High roof"), ("extra_high", "Extra-high roof"))
SIDES = (("right", "Sliding door on the right"), ("both", "Sliding doors on both sides"), ("none", "No side door"))
REARS = (("doors", "Two doors"), ("glass", "Two doors with windows"), ("wide", "Two doors, 270 degrees"), ("gate", "Tailgate"))
DRIVES = (("front", "Front-wheel drive"), ("rear", "Rear-wheel drive"), ("twin", "Rear-wheel drive, twin tyres"), ("four", "Four-wheel drive, raised"))
POWERS = (("engine", "Engine"), ("battery", "Battery"), ("engine_rear", "Engine at the rear"))
WALLS = (("solid", "Closed"), ("window", "With a window"), ("none", "None"))
RIMS = (("cover", "Wheel covers"), ("steel", "Steel"), ("slots", "Steel, silver"), ("steel_old", "Steel, old, chromed cap"), ("aero", "Smooth covers"))
DOORS = (("closed", "Closed"), ("driver", "Driver's door open"), ("slide", "Sliding door open"), ("rear", "Rear doors open"), ("work", "Sliding and rear doors open"))
GROUPS = ("Van", "Doors", "Drive", "Inside", "On the roof", "Outside", "Body", "Wheels", "Condition")

# triangles: close, near, light ("cab" = the van itself). The whole van: 200,000, 60,000, 6,000 (tasks/0887-vans-you-put-together.md)
BUDGET = {"cab": (120000, 38000, 4200), "wheel": (9000, 2200, 150), "axle": (4000, 700, 40), "under": (8000, 900, 100), "body": (50000, 9000, 700), "thing": (12000, 1200, 190)}
FAR = {"cab": 120, "wheel": 28, "axle": 0, "under": 0, "body": 48, "thing": 12}


# --------------------------------------------------------------------------------------------- what a module says
@dataclass(frozen=True)
class Step:
    """One length as sold: its wheelbase, its length over all, which roofs it is sold with."""
    id: str                             # "l1", "l2", …
    wheelbase: float
    length: float
    roofs: tuple = ("low",)
    forms: tuple = VANS                 # which of ``FORMS`` it is made as
    bare: float = 0.0                   # its length as a bare chassis cab; 0 = as ``length``


@dataclass(frozen=True)
class Roof:
    high: float                         # metres over all, on the road
    load: float = .15                   # tonnes it may carry, the rack counted


@dataclass(frozen=True)
class VanSeam:
    """Where a van leaves room for others (metres; front axle x = 0, road z = 0), as drawn: on the road, not raised."""
    front: float                        # its nose
    width: float
    back: float                         # the cab's back wall: bulkhead, or where a body begins; with a crew cab further back
    floor: float                        # the load floor above the road; on a chassis cab: the frame's upper edge
    half: float                         # inside, from the middle to the wall, at the floor
    half_top: float                     # … and just under the roof
    tail: float = 0.0                   # x of the rear doors' inner side
    ceiling: float = .08                # what the roof takes from the height inside
    side: tuple = (0.0, 0.0)            # the side door's opening: from x, to x
    boxes: tuple = (.62, .50)           # from the middle to a wheel box: single tyres, twin tyres
    arch: float = .48                   # half a wheel box's length
    top: tuple = (0.0, 0.0, .70)        # the roof where things may stand: from x, to x, half its width
    mounts: dict = field(default_factory=dict)      # "bumper" -> Mount


@dataclass(frozen=True)
class Van(Module):
    """A van type = a design of the kind "van", ``van_<id>``. ``seam(v)`` -> VanSeam."""
    seam: Callable = None
    steps: tuple = ()
    roofs: dict = field(default_factory=dict)       # {"low": Roof(2.36, .30), …}
    forms: dict = field(default_factory=dict)       # {"closed": 8, "crew": 2}: what it is made as, and how often it is seen
    sides: tuple = ("right", "both", "none")
    rears: tuple = ("doors", "glass", "wide")
    drives: tuple = ("front",)
    powers: tuple = ("engine",)
    opens: tuple = ()                   # of ``DOORS``: what its shape can open
    tyre: tuple = (.340, .215, .2032)   # outer radius, width, rim radius
    twin: tuple = (.357, .205, .2032)   # the same with twin tyres at the rear
    track: tuple = (.86, .86)           # the middle of the left wheel: front, rear
    rims: tuple = ("steel",)
    gross: dict = field(default_factory=dict)       # tonnes it may weigh by drive; "battery": with a battery
    kerb: float = 1.9                   # tonnes empty: its shortest, its lowest roof, one engine
    battery: float = .35                # tonnes more with a battery
    raised: dict = field(default_factory=lambda: {"twin": .035, "four": .05})      # how much higher the body stands with this drive
    floors: dict = field(default_factory=dict)      # … and how much higher the load floor lies in it: {"rear": .10}
    behind: tuple = (.70, .55)          # a body behind the rear axle: least, most as a share of the wheelbase
    seats: int = 3                      # in the front
    rules: tuple = ()                   # ``spec.Rule``: what is not sold together
    usual: dict = field(default_factory=dict)       # what a new one has: {"length": "l2", "roof": "high", "at_rear": ("step",)}
    offered: bool = False
    colour: str = "RAL 9016"
    about: str = ""
    often: float = 1.0
    waist: Callable = lambda v: 1.0
    role = "van"

    def __post_init__(self):
        if self.asks:
            raise ValueError(f"van '{self.id}': a type asks for nothing, it always gets {', '.join(SHELL)}")


@dataclass(frozen=True)
class Thing(TF.Thing):
    """Something in or on a van. ``where``: wall | floor | roof | rear | front | outside (the truck's ``room``, ``grow``, ``likes``,
    ``slots``, ``area``, ``high``, ``most``, ``fills`` mean the same)."""
    where: str = "wall"
    mount: str = "middle"               # on the roof: front | middle | rear = what ``area`` counts from
    deep: Callable = lambda v: .35      # on a wall: how far it stands into the van
    wide: Callable = lambda v: 1.2      # on the floor: its width
    over: bool = True                   # on a wall: may stand over the wheel box
    on: str = ""                        # on the roof: stands on what gives this tag (a ladder on a "rack")
    people: Callable = lambda v: 0      # seats it brings


# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    **{n: TF.FACTS[n] for n in ("frame_z", "axle_z", "tyre_r", "tyre_w", "rim_r", "rim", "driven", "steered", "twin", "track", "length", "wide", "bed", "load", "side", "cab_back", "cab_roof", "cab_width", "gap")},
    "wheelbase": "metres", "rear": "x of its rear end", "front": "x of its nose", "floor_z": "the load floor above the road", "roof_z": "the roof above the road", "van_width": "its width",
    "inside_high": "from the load floor to the roof", "roof_half": "half the width of the roof where things may stand", "form": "closed … platform", "roof": "low … extra_high", "side_door": "right, both, none",
    "rear_doors": "doors, glass, wide, gate", "drive": "front, rear, twin, four", "power": "engine, battery, engine_rear", "door_from": "x where the side door's opening begins", "door_to": "… and ends",
    "bulkhead": "x of the wall behind the seats"}
# what a van type always gets, without asking
SHELL = ("form", "wheelbase", "rear", "roof", "high", "floor_up", "side_door", "rear_doors", "wall", "doors", "power")

SHELF = Shelf(("van_base", "van_bodies", "van_fit", "van_people", "vans_new", "vans_first"), FACTS, once=("vans_first",))     # a van in ``vans_new`` replaces the first one
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


def van_of(sp: dict) -> Van:
    return module("van", sp["design"][len("van_"):])


def designs() -> list:
    """The van types as designs of the kind "van"."""
    return [Design("van_" + t.id, t.label, "van", lambda sp: FRAME.layout(sp).size(), make, version=t.version, weight=t.often, offered=t.offered, colour=t.colour, about=t.about,
                   zones=lambda sp: form_of(sp) in OPEN and body_of(sp) is not None, waist=lambda sp: FRAME.layout(sp).waist(), couplings=lambda sp: FRAME.layout(sp).coupling(), fields=(), frame=FRAME)
            for t in sorted(modules("van"), key=lambda t: t.id)]


# --------------------------------------------------------------------------------------------- the choices of a van
def _pick(names, ids, lead=None, weights=None) -> tuple:
    """Options from a list above: those there are, ``lead`` first, else in the order of ``ids``."""
    got = [Option(i, dict(names)[i], (weights or {}).get(i, 1.0)) for i in ids]
    return tuple(sorted(got, key=lambda o: o.id != lead))


@lru_cache(None)
def _things(where: str) -> tuple:
    return tuple(Option(m.id, m.label, m.weight, m.fields) for m in modules("thing") if m.where == where)


def step_label(s: Step) -> str:
    return f"{s.length:.2f} m, wheelbase {s.wheelbase:.2f} m"


@lru_cache(None)
def _fixed(i: str, chassis: bool) -> tuple:
    """The choices that depend on nothing but the type and whether a body stands behind the cab."""
    t = module("van", i)
    lead = t.usual.get

    def one(n, label, names, ids, group, shape=True, weights=None):
        return Field(n, label, _pick(names, ids, lead(n), weights), shape, group)

    def some(n, label, where, group):
        return Several(n, label, _things(where), True, group)
    steps = one("length", "Length", [(s.id, step_label(s)) for s in t.steps], [s.id for s in t.steps], "Van")
    out = [one("form", "Build", FORMS, [n for n, _l in FORMS if n in t.forms], "Van", weights=t.forms), steps]
    if not chassis:
        out += [one("roof", "Roof", ROOFS, [n for n, _l in ROOFS if n in t.roofs], "Van")]
    out += [Number("under", "Must fit under", 1.80, 3.50, .05, "m", False, "Van"), Number("load", "Load", 0.0, 4.0, .05, "t", False, "Van")]
    out += [replace(f, id="van_" + f.id, group="Van") for f in t.fields]
    if not chassis:
        out += [one("side_door", "Side door", SIDES, t.sides, "Doors", weights={"right": 8, "both": 2, "none": 1}),
                one("rear_doors", "Rear doors", REARS, t.rears, "Doors", weights={"doors": 6, "glass": 4, "wide": 2, "gate": 2})]
    out += [one("drive", "Drive", DRIVES, t.drives, "Drive", weights={"front": 5, "rear": 4, "twin": 1, "four": .6}), one("power", "Power", POWERS, t.powers, "Drive", weights={"engine": 4, "battery": 1, "engine_rear": 4})]
    if not chassis:
        out += [one("wall", "Wall behind the seats", WALLS, [w for w, _l in WALLS], "Inside", weights={"solid": 6, "window": 3, "none": 1}), some("left", "Along the left wall", "wall", "Inside"),
                some("right", "Along the right wall", "wall", "Inside"), some("floor", "On the floor", "floor", "Inside")]
    out += [some("on_roof", "On the roof", "roof", "On the roof"), some("at_rear", "At the rear", "rear", "Outside"), some("at_front", "At the front", "front", "Outside"), some("outside", "Along the sides", "outside", "Outside")]
    last = [one("rim", "Rims", RIMS, t.rims, "Wheels"), one("doors", "Doors", DOORS, [d for d, _l in DOORS if d == "closed" or d in t.opens], "Condition", weights={d: float(d == "closed") for d, _l in DOORS})]
    return tuple(out), tuple(last)


@lru_cache(None)
def _of_body(i: str) -> tuple:
    """The body behind a cab, and its own choices."""
    out = [Field("body", "Body", (*(Option(m.id, m.label, m.weight) for m in modules("body")), Option("none", "None, a bare chassis", .3)), True, "Body")]
    m = module("body", i)
    if m is not None:
        out.append(Number("body_length", "Body length", *m.length[:3], "m", True, "Body"))
        out += [replace(f, id="body_" + f.id, group="Body") for f in m.fields]
    return tuple(out)


def form_of(sp: dict) -> str:
    t = van_of(sp)
    v = sp.get("form")
    return v if v in t.forms else _fixed(t.id, False)[0][0].options[0].id


def body_of(sp: dict) -> Optional[Body]:
    """The body on a chassis; None = none, or a van."""
    v = sp.get("body")
    return None if form_of(sp) not in OPEN or v == "none" else module("body", v) or next(iter(modules("body")), None)


def fields(sp: dict) -> tuple:
    chassis = form_of(sp) in OPEN
    head, last = _fixed(sp["design"][len("van_"):], chassis)
    b = body_of(sp)
    return (*head, *(_of_body(b.id if b else "none") if chassis else ()), *last)


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole van as one model."""
    lay = FRAME.layout(sp)
    ps = lay.pieces()
    m = joined(ps, lay.axle_list(), level, split, BUDGET)
    warp, up = getattr(m.skin, "warp", None), lay.up                  # (the far shape is made from the skin: longer, higher, raised as the van is)
    m.warp = lambda P: (warp(P) if warp else P) + [0, 0, up]
    return m


class VanFrame(Frame):
    shelf = SHELF
    limits = (BUDGET, FAR)
    order = ("at_front", "outside", "at_rear", "on_roof", "floor", "right", "left", "load", "under", "rim", "wall", "doors", "rear_doors", "side_door", "body_length", "power", "drive", "roof", "length", "body", "form")
    size_fields = ("body_length", "body_height", "body_width", "on_roof", "at_rear", "length", "roof", "body")
    lead = ("form", "body", "length", "roof", "drive")
    prefixes = ("body",)

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        from .van_space import Layout
        return Layout(sp)

    def unlike(self, sp, name, a, b) -> float:
        t = van_of(sp)
        if name == "length":                                          # the nearest length first
            s = {q.id: q.length for q in t.steps}
            return abs(s.get(a, 0) - s.get(b, 0))
        if name == "form":                                            # a van before a chassis
            return float((a in OPEN) != (b in OPEN))
        if name == "body":
            x, y = module("body", a), module("body", b)
            return 9.0 if x is None or y is None else len(set(x.gives) ^ set(y.gives))
        return 0.0

    def _step(self, sp, bad, keep, fresh):
        """As for every vehicle; a size as sold is a length and a roof, so both may change at once."""
        got = super()._step(sp, bad, set(keep) - set(fresh), fresh)      # (in a list only what is new in it stays)
        if got is not None or form_of(sp) in OPEN or {"length", "roof"} & set(keep):
            return got
        t = van_of(sp)
        now = next((s for s in t.steps if s.id == sp.get("length")), t.steps[0])
        sizes = sorted(((s, r) for s in t.steps for r in s.roofs), key=lambda q: (abs(q[0].length - now.length), t.roofs[q[1]].high))
        for c in bad[:3]:
            if {"length", "roof"} <= set(c.fields):
                for s, r in sizes:
                    u = {**sp, "length": s.id, "roof": r}
                    left = self.faults(u)
                    if len(left) < len(bad) and all(x.text != c.text for x in left):
                        return u, f"{step_label(s)[:6]} long with {small(dict(ROOFS)[r])} instead of {now.length:.2f} m with {small(dict(ROOFS).get(sp.get('roof'), 'its roof'))}: {small(c.text)}"
        return None

    def with_design(self, sp, design_id, chosen) -> dict:
        """Another type has other steps: the nearest length and the roof of the same name stay when they were chosen by hand."""
        out = super().with_design(sp, design_id, chosen)
        f = next((f for f in self.fields(sp) if f.id == "length"), None) if design_id != sp.get("design") and str(sp.get("design", "")).startswith("van_") and module("van", sp["design"][4:]) else None
        if f is not None and "length" not in chosen and sp.get("length") not in (None, f.options[0].id):
            had = next((s.length for s in van_of(sp).steps if s.id == sp["length"]), None)
            if had is not None:
                out["length"] = min(van_of(out).steps, key=lambda s: abs(s.length - had)).id
        return out

    def title(self, sp) -> str:
        lay = self.layout(sp)
        words = [van_of(sp).label]
        for n in ("form", "body", "roof", "drive", "power"):
            f = self.field(sp, n)
            if f is not None and sp.get(n) not in (None, f.options[0].id if n != "form" else "closed"):
                words += [o.label for o in f.options if o.id == sp[n] and o.id != "none"]
        return ", ".join([words[0]] + [w[:1].lower() + w[1:] for w in words[1:]] + [f"{lay.size().length:.1f} m"])


FRAME = VanFrame()


def _clear():
    for f in (_things, _fixed, _of_body):
        f.cache_clear()
    FRAME.forget()


SHELF.changed.append(_clear)
