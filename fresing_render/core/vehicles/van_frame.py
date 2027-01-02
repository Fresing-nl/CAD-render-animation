"""What the modules of a van say (task 0887a; no Blender). How to write one: ``tasks/0887/VAN-API.md``.

A van is put together like a truck: modules found by their name, places handed out by ``van_space.py``, sentences for what does not fit. What
holds for every vehicle is in ``modular.py``; ``Body``, ``Mount`` and ``Shape`` are the truck's (``truck_frame.py``).

Two things differ. A van's **length and height are steps as sold**, never a free number: ``Van.steps`` and ``Van.roofs``. And a van has an
**inside**: two walls, a floor between them, wheel boxes, doors that must stay free.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from functools import lru_cache
from itertools import combinations, product
from typing import Callable, Optional

from . import kit, slots as SL, spec as SP, truck_frame as TF
from .modular import Frame, Module, Shelf, first, joined, small
from .spec import Design, Field, Number, Option, Several, entry
from .truck_frame import Body, Crane, Mount, Shape                                        # noqa: F401 - the modules take them from here

FORMS = (("closed", "Closed van"), ("crew", "Crew van"), ("half", "Half glazed"), ("glazed", "Glazed all round"),
         ("chassis", "Chassis cab"), ("chassis_crew", "Chassis with crew cab"), ("platform", "Platform cab"))
OPEN = ("chassis", "chassis_crew", "platform")          # behind the cab stands a body of its own
VANS = tuple(i for i, _l in FORMS if i not in OPEN)
CRANE_AT = {"behind_cab": "Behind the cab", "rear_right": "On the bed, right at the rear", "rear_left": "On the bed, left at the rear", "front_right": "On the bed, right behind the headboard",
            "front_left": "On the bed, left behind the headboard", "rear_door": "Beside the rear doors", "side_door": "Beside the sliding door"}
INDOORS = ("rear_door", "side_door")                    # a crane's places inside a van; the others are on a chassis
GLAZED = ("crew", "half", "glazed")                     # the builds with side windows (``van_people/_windows.py``)
ROOFS = (("low", "Low roof"), ("medium", "Medium roof"), ("high", "High roof"), ("extra_high", "Extra-high roof"))
SIDES = (("right", "Sliding door on the right"), ("both", "Sliding doors on both sides"), ("none", "No side door"))
REARS = (("doors", "Two doors"), ("glass", "Two doors with windows"), ("wide", "Two doors, 270 degrees"), ("gate", "Tailgate"))
DRIVES = (("front", "Front-wheel drive"), ("rear", "Rear-wheel drive"), ("twin", "Rear-wheel drive, twin tyres"), ("four", "Four-wheel drive, raised"))
POWERS = (("engine", "Engine"), ("battery", "Battery"), ("engine_rear", "Engine at the rear"))
WALLS = (("solid", "Closed"), ("window", "With a window"), ("none", "None"))
RIMS = (("cover", "Wheel covers"), ("steel", "Steel"), ("slots", "Steel, silver"), ("steel_old", "Steel, old, dark cap"), ("aero", "Smooth covers"), ("steel_ovals", "Steel, large holes"),
        ("classic", "Painted steel, domed bright cap"), ("whitewall", "White-wall tyres"))
DOORS = (("closed", "Closed"), ("driver", "Driver's door open"), ("slide", "Sliding door open"), ("rear", "Rear doors open"), ("work", "Sliding and rear doors open"))
GROUPS = ("Van", *SL.GROUPS, "Doors", "Drive", "Inside", "On the roof", "Outside", "Body", "Crane", "Wheels", "Condition")

# triangles: close, near, light ("cab" = the van itself). The whole van: 200,000, 60,000, 12,000 (tasks/0885, "Triangles"; the first shapes stay far below)
BUDGET = {"cab": (145000, 48500, 9000), "wheel": (9000, 2200, 500), "axle": (4000, 700, 40), "under": (8000, 900, 100), "body": (50000, 9000, 700), "crane": (60000, 6000, 450), "thing": (12000, 1200, 190)}
FAR = {"cab": 120, "wheel": 28, "axle": 0, "under": 0, "body": 48, "crane": 24, "thing": 12}
BUDGET["part"], FAR["part"] = SL.LIMIT, 0                              # a part in a slot of the van (``slots.py``)
BUDGET["seating"], FAR["seating"] = (75000, 13500, 190), 12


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
    dip: float = 0.0                    # how much lower the roof lies there than its highest point (a short cab's roof still rises)
    mounts: dict = field(default_factory=dict)      # "bumper" -> Mount; "grille": when it is not said, over the bumper (``van_space.GRILLE``)
    panel: float = .07                  # how far ahead of its rear end the rear doors' sheet lies, at the number plate (0887f)
    free: tuple = ()                    # what a mark on the rear doors leaves free (handle, badge): ((from y, to y, from z, to z), …), left = +y
    glass: tuple = (.12, .72, 1.40, 2.00)           # a window in the left rear door: from y, to y, from z, to z
    long: float = 0.0                   # length including the chosen face
    bed: float = 0.0                    # length of the matching pick-up bed
    driver: tuple = ()                  # where the driver sits: x, y, z of the hips on the cushion (0887g); () = nobody can sit there
    wheel: tuple = ()                   # the steering wheel: x, y, z of its middle, how far it leans from upright (radians), its radius
    beside: tuple = ()                  # y of the other seats in the front, on the driver's x and z
    second: tuple = ()                  # a crew cab's second row: x, (y, …), z of the hips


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
    tired: float = 0.0                  # how old its paint looks: 0 new … 1 dull and faded all over (``Design.tired``)
    waist: Callable = lambda v: 1.0
    slots: tuple = ()                   # ``slots.Slot``: what of it can be changed for another part (tasks/0903/PARTS-API.md)
    hinges: object = field(default_factory=dict)    # {"door_fl": kit.Door(…), "door_side": …}: what parts can hang on; a right door follows from the left one
    stands: Callable = None             # stands(v) -> {"door_fl": 1.0}: what is open; None = as ``v.doors`` says
    words: dict = field(default_factory=dict)       # {"side_door": {"right": "Side door on the right"}}: another name than in the lists above
    odds: dict = field(default_factory=dict)        # {"roof": {"low": 6, "high": 1}}: how often, where the lists above say nothing
    belt: bool = False                  # its shape has two zones along its dividing line (0 below it, 1 above): it can be painted in two colours there
    role = "van"

    def __post_init__(self):
        if self.asks:
            raise ValueError(f"van '{self.id}': a type asks for nothing, it always gets {', '.join(SHELL)}")


@dataclass(frozen=True)
class Thing(TF.Thing):
    """Something in or on a van. ``where``: wall | floor | cab | roof | rear | front | outside | inside (the truck's ``room``, ``grow``, ``likes``,
    ``slots``, ``area``, ``high``, ``most``, ``fills`` mean the same). ``inside`` = on the walls, the floor and the ceiling of the load space, over
    its whole length: it takes no place, but ``thick`` from the room at the walls and under the roof."""
    where: str = "wall"
    mount: str = "middle"               # on the roof: front | middle | rear = what ``area`` counts from; on the floor: rear = at the rear doors; cab: driver | second
    deep: Callable = lambda v: .35      # on a wall: how far it stands into the van
    wide: Callable = lambda v: 1.2      # on the floor: its width
    over: bool = True                   # on a wall: may stand over the wheel box
    above: bool = False                 # on the floor: stands over the wheel boxes too (seats)
    kind: str = "thing"                 # whose limit of triangles it has: "thing", or "seating" for many seats
    on: str = ""                        # on the roof: stands on what gives this tag (a ladder on a "rack")
    people: Callable = lambda v: 0      # seats it brings
    thick: Callable = lambda v: 0.0     # inside: metres it takes from each wall and from the ceiling
    beams: Callable = lambda v: 0       # main beams it adds to the van's own two
    road: Callable = lambda v: ""       # one sentence when it may not be used, or not be fitted, on the public road


# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    **{n: TF.FACTS[n] for n in ("frame_z", "axle_z", "tyre_r", "tyre_w", "rim_r", "rim", "driven", "steered", "twin", "track", "length", "wide", "bed", "load", "side", "cab_back", "cab_roof", "cab_width", "gap", "floor", "rear_open", "crane_at", "bed_floor", "to_rear", "to_board", "wheels_at")},
    "corner": "crane: right or left, \"\" = behind the cab", "door": "crane: rear_door or side_door", "door_open": "crane: \"yes\" = that door stands open, \"never\" = this van cannot open it",
    "wheelbase": "metres", "rear": "x of its rear end", "front": "x of its nose", "floor_z": "the load floor above the road", "roof_z": "the roof above the road", "van_width": "its width",
    "inside_high": "from the load floor to the roof", "roof_half": "half the width of the roof where things may stand", "form": "closed … platform", "roof": "low … extra_high", "side_door": "right, both, none",
    "rear_doors": "doors, glass, wide, gate", "drive": "front, rear, twin, four", "power": "engine, battery, engine_rear", "door_from": "x where the side door's opening begins", "door_to": "… and ends",
    "bulkhead": "x of the wall behind the seats", "tail": "x of the rear doors' inner side", "half": "from the middle to the wall inside, at the floor", "half_top": "... and under the roof",
    "box_in": "from the middle to a wheel box", "box_high": "how high a wheel box stands above the load floor", "arch": "half a wheel box's length", "panel": "from its rear end ahead to the rear doors' sheet",
    "roof_from": "x from where back the roof is flat", "roof_to": "... and to where", "rear_glass": "a window in the left rear door: from y, to y, from z, to z; () = none",
    "rear_free": "what a mark on the rear doors leaves free", "doors": "which stand open", **SL.FACTS,
    "sill": "x of the side door's front end behind the wall behind the seats (metres back from the place where the load space begins)",
    "wheel_ahead": "the steering wheel ahead of the driver's hips", "wheel_above": "… above them", "wheel_lean": "… its lean from upright, radians", "wheel_radius": "… its radius",
    "beside": "y of the other seats in the front, from the driver", "second": "y of the second row's seats, from the van's middle"}
# what a van type always gets, without asking
SHELL = ("form", "wheelbase", "rear", "roof", "high", "floor_up", "side_door", "rear_doors", "wall", "doors", "drive", "power", "twin")

SHELF = Shelf(("van_base", "van_bodies", "van_cranes", "van_fit", "van_people", "van_parts", "vans_new", "vans_first"), FACTS, once=("vans_first",))     # a van in ``vans_new`` replaces the first one
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


def van_of(sp: dict) -> Van:
    return module("van", sp["design"][len("van_"):])


def designs() -> list:
    """The van types as designs of the kind "van"."""
    return [Design("van_" + t.id, t.label, "van", lambda sp: FRAME.layout(sp).size(), make, version=t.version, weight=t.often, offered=t.offered, colour=t.colour, about=t.about, tired=t.tired,
                   zones=lambda sp: not van_of(sp).belt and form_of(sp) in OPEN and body_of(sp) is not None, waist=lambda sp: FRAME.layout(sp).waist(), couplings=lambda sp: FRAME.layout(sp).coupling(), fields=(), frame=FRAME, belt=t.belt)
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
        return Field(n, label, _pick([(q, t.words.get(n, {}).get(q, w)) for q, w in names], ids, lead(n), t.odds.get(n, weights)), shape, group)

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
                some("right", "Along the right wall", "wall", "Inside"), some("floor", "On the floor", "floor", "Inside"), some("inside", "Walls, floor and ceiling", "inside", "Inside")]
    out += [some("in_front", "In the seats", "cab", "Inside")]
    out += [some("on_roof", "On the roof", "roof", "On the roof"), some("at_rear", "At the rear", "rear", "Outside"), some("at_front", "At the front", "front", "Outside"), some("outside", "Along the sides", "outside", "Outside")]
    last = [one("rim", "Rims", RIMS, t.rims, "Wheels"), one("doors", "Doors", DOORS, [d for d, _l in DOORS if d == "closed" or d in t.opens], "Condition", weights={d: float(d == "closed") for d, _l in DOORS})]
    return tuple(out), tuple(last)


@lru_cache(None)
def _of_body(i: str, lead: str = "") -> tuple:
    """The body behind a cab, and its own choices; ``lead`` = the one a type is mostly built with."""
    out = [Field("body", "Body", (*(Option(m.id, m.label, m.weight) for m in sorted(modules("body"), key=lambda m: m.id != lead)), Option("none", "None, a bare chassis", .3)), True, "Body")]
    m = module("body", i)
    if m is not None:
        out.append(Number("body_length", "Body length", *m.length[:3], "m", True, "Body"))
        out += [replace(f, id="body_" + f.id, group="Body") for f in m.fields]
    return tuple(out)


@lru_cache(None)
def _of_crane(i: str, chassis: bool) -> tuple:
    """The crane, its place and its own choices: another list on a chassis than in a van."""
    fits = [m for m in modules("crane") if chassis != (m.places[0] in INDOORS)]
    if not fits:
        return ()
    out = [Field("crane", "Crane", (Option("none", "None", 14), *(Option(m.id, m.label, m.weight) for m in fits)), True, "Crane")]
    m = next((m for m in fits if m.id == i), None)
    if m is not None:
        out.append(Field("crane_at", "Crane's place", tuple(Option(p, CRANE_AT[p], 1) for p in m.places), True, "Crane"))
        out += [replace(f, id="crane_" + f.id, group="Crane") for f in m.fields]
    return tuple(out)


def crane_of(sp: dict) -> Optional[Crane]:
    m = module("crane", sp.get("crane"))
    return m if m is not None and (form_of(sp) in OPEN) != (m.places[0] in INDOORS) else None


def form_of(sp: dict) -> str:
    t = van_of(sp)
    v = sp.get("form")
    return v if isinstance(v, str) and v in t.forms else _fixed(t.id, False)[0][0].options[0].id


def body_of(sp: dict) -> Optional[Body]:
    """The body on a chassis; None = none, or a van."""
    v = sp.get("body")
    return None if form_of(sp) not in OPEN or isinstance(v, str) and v == "none" else module("body", v) or module("body", van_of(sp).usual.get("body")) or next(iter(modules("body")), None)


def fields(sp: dict) -> tuple:
    chassis = form_of(sp) in OPEN
    head, last = _fixed(sp["design"][len("van_"):], chassis)
    if form_of(sp) not in GLAZED:
        head = tuple(f for f in head if f.id not in ("van_glass", "van_vents"))
    b, c = body_of(sp), crane_of(sp)
    return (*head, *SL.fields(SHELF, van_of(sp), {**sp, "form": form_of(sp)}), *(_of_body(b.id if b else "none", van_of(sp).usual.get("body", "")) if chassis else ()), *_of_crane(c.id if c else "none", chassis), *last)


@lru_cache(None)
def _every() -> frozenset:
    """Every choice any van has."""
    return frozenset(f.id for t in modules("van") for chassis in (False, True) for q in _fixed(t.id, chassis) for f in q) | {"body", "crane", *SL.SLOTS}


def chosen_words(f, v) -> list:
    """What was chosen here by hand, in words; nothing when it is as on a new one."""
    if v is None or v == first(f) or not f.takes(v):
        return []
    if f.sort == "several":
        return [f.option(entry(e)[0]).label for e in v]
    return [f"{f.label}: {small(next(o.label for o in f.options if o.id == v))}" if f.sort == "one" else f"{f.label} {v:g} {f.unit}"]


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole van as one model."""
    lay = FRAME.layout(sp)
    ps = lay.pieces()
    m = joined(ps, lay.axle_list(), level, split, BUDGET)
    warp, up = getattr(m.skin, "warp", None), lay.up                  # (the far shape is made from the skin: longer, higher, raised as the van is)
    m.warp = lambda P: (warp(P) if warp else P) + [0, 0, up]
    return m


class VanFrame(Frame):
    full = True
    shelf = SHELF
    limits = (BUDGET, FAR)
    most = (60000, 12000)                                   # normal, traffic: ``bake.model``
    order = ("in_front", "at_front", "outside", "at_rear", "on_roof", "floor", "right", "left", "load", "under", "rim", "wall", "doors", "rear_doors", "side_door", "body_length", "power", "drive", "roof", "crane_at", "crane", "length", "body", "form")
    size_fields = ("body_length", "body_height", "body_width", "on_roof", "at_rear", "length", "roof", "crane", "crane_at", "body", "bumper", "rearbumper")
    lead = ("form", "body", "crane", "length", "roof", "drive")
    prefixes = ("body", "crane", *SL.SLOTS)

    def full_for(self, sp):
        """Limit Full to the two builds that have a working interior and opening panels."""
        if sp.get("design") == "van_classic":
            return form_of(sp) == "closed" and sp.get("van_face", "split") == "split"
        return (sp.get("design") == "van_large" and form_of(sp) == "chassis" and sp.get("drive", "front") == "front"
                and sp.get("power", "engine") == "engine" and sp.get("body") == "tipper" and sp.get("body_ways") == "rear")

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        from .van_space import Layout
        return Layout(sp)

    def unlike(self, sp, name, a, b) -> float:
        if name in SL.SLOTS:
            return SL.unlike(name, b)
        t = van_of(sp)
        if name == "length":                                          # the nearest length first
            s = {q.id: q.length for q in t.steps}
            return abs(s.get(a, 0) - s.get(b, 0))
        if name == "form":                                            # a van before a chassis
            return float((a in OPEN) != (b in OPEN))
        if name == "crane":                                           # no crane at all comes last
            return 9.0 if "none" in (a, b) else 0.0
        if name == "body":
            x, y = module("body", a), module("body", b)
            return 9.0 if x is None or y is None else len(set(x.gives) ^ set(y.gives))
        return 0.0

    # ---- what gives way
    def change(self, sp, choices) -> tuple:
        """As for every vehicle; and what went because the other build does not have it is said."""
        base = self.whole(sp) if SP._framed(sp) is self else sp                         # (a damaged text can be put right by any click)
        gone, was = [], crane_of(base) if SP._framed(base) is self else None
        if was is not None and "crane" not in choices and choices.get("form") in van_of(base).forms and (choices["form"] in OPEN) != (form_of(base) in OPEN):
            base = {k: v for k, v in base.items() if k != "crane" and not k.startswith("crane_")}
            gone = [f"{was.label}: gone, a {small(dict(FORMS)[choices['form']])} has no place for it"]
        if SP._framed(base) is self:                                 # what the page shows ("1.85 m long") goes back as it is written: long by itself, so the next thing still finds room
            lay = self.layout(base)
            for n in [n for n, v in choices.items() if isinstance(v, list) and n in {f.id for f in self.fields(base) if f.sort == "several"}]:
                shown = {json.dumps(entry(a), sort_keys=True): b for a, b in zip(lay.value(n) or (), lay.listed(n))}
                choices = {**choices, n: [shown.get(json.dumps(entry(e), sort_keys=True), e) if entry(e) is not None else e for e in choices[n]]}
        try:
            out, said = super().change(base, choices)
            said = [*gone, *said]
        except ValueError as e:
            if "has no choice '" in str(e):
                raise ValueError("This van does not have that choice") from None
            raise
        if base is not sp:
            from .van_space import unknown
            said = [*(unknown(f, sp[f.id]) + "; it went" for f in self.fields(base) if f.id in sp and sp[f.id] is not None and not f.takes(sp[f.id]) and f.id not in choices), *said]
        if SP._framed(out) is not self:
            return out, said
        now = {f.id for f in self.fields(out)}
        out = {k: v for k, v in out.items() if k in now or k not in _every() and k.partition("_")[0] not in self.prefixes}
        if any(n == "crane" or n.startswith("crane_") for n in choices) and crane_of(out) is not None:
            said = [*said, self.layout(out).crane_says()]
        out |= {f.id: first(f) for f in self.fields(out) if f.id not in out}            # (a van that got windows: which glass)
        return out, said

    def _lost(self, sp, t, choices, other) -> list:
        """A van that becomes a chassis, or the other way round: what the other build has no place for, in one sentence."""
        if (form_of(sp) in OPEN) == (form_of(t) in OPEN):
            return super()._lost(sp, t, choices, other)
        now = {f.id for f in self.fields(t)}
        lost = [w for f in self.fields(sp) if f.id not in now and f.id not in choices for w in chosen_words(f, sp.get(f.id))]
        if not lost:
            return []
        build = small(dict(FORMS)[form_of(t)]) + (" van" if form_of(t) in ("half", "glazed") else "")
        return [f"{lost[0]}{', ' if lost[1:] else ''}{', '.join(small(w) for w in lost[1:])}: gone, a {build} has no place for {'them' if len(lost) > 1 else 'it'}"]

    def whole(self, sp) -> dict:
        """The van without what no van can have: a list that is a number, a thing the app does not have any more."""
        out = dict(sp)
        for f in self.fields(sp):
            v = out.get(f.id)
            if v is None or f.takes(v):
                continue
            ok = [e for e in v if f.takes([e])] if f.sort == "several" and isinstance(v, list) else []
            out[f.id] = ok if ok and f.takes(ok) else first(f)
        return out

    def give_way(self, sp, keep, fresh=None) -> tuple:
        """The fewest changes that make room. A van never becomes a chassis by itself, nor a chassis a van; a garage's height never gives way."""
        bad = self.faults(sp)
        if not bad:
            return sp, []
        keep, fresh = set(keep) | ({"under"} if sp.get("under") is not None else set()), fresh or {}
        few = self._few(sp, bad, keep, fresh)
        best = None
        for more in (set(), {"form"}):
            try:
                t, said = super().give_way(sp, keep | more, fresh)
            except ValueError:
                continue
            if (form_of(t) in OPEN) == (form_of(sp) in OPEN) and self._stays(t, fresh):
                usual = any(q.startswith("The other choices are") for q in said)
                best = (len(said) + 20 * usual, t, said)
                break
        if few is not None and (best is None or len(few[1]) < best[0]):
            return few
        if best is None:
            raise ValueError(bad[0].text)
        return best[1:]

    def _stays(self, t, fresh) -> bool:
        """Is what was just put into a list still there?"""
        for n, new in fresh.items():
            f = self.field(t, n)
            have = [json.dumps(entry(e)) for e in t.get(n) or ()]
            if f is None or any(e not in have for e in new):
                return False
        return True

    def _few(self, sp, bad, keep, fresh):
        """One, two or three of the van's own choices changed at once, the least important first; None = that does not do it."""
        t, chassis = van_of(sp), form_of(sp) in OPEN
        now = next((s for s in t.steps if s.id == sp.get("length")), t.steps[0])
        lever = {}
        for n in ("drive", "power", "wall", "side_door", "rear_doors"):
            f = self.field(sp, n)
            if f is not None and n not in keep and len(f.options) > 1:
                lever[n] = [{n: o.id} for o in f.options if o.id != sp.get(n)]
        sizes = [{"length": s.id, **({} if chassis else {"roof": r})} for s in sorted(t.steps, key=lambda s: abs(s.length - now.length)) for r in (("",) if chassis else sorted(s.roofs, key=lambda r: t.roofs[r].high))]
        sizes = [q for q in sizes if all(q[n] == sp.get(n) for n in q if n in keep) and any(q[n] != sp.get(n) for n in q)]
        if sizes:
            lever["size"] = sorted(sizes, key=lambda q: sum(q[n] != sp.get(n) for n in q))
        if "form" not in keep:
            lever["form"] = [{"form": n} for n in t.forms if n != sp.get("form") and (n in OPEN) == chassis]
        for n in (1, 2, 3):
            for names in combinations(lever, n):
                for ways in product(*(lever[k] for k in names)):
                    new = {k: v for w in ways for k, v in w.items()}
                    u = {**sp, **new}
                    if self.faults(u) or not self._stays(u, fresh):
                        continue
                    return u, [self._said(sp, u, w, bad) for w in ways]
        return None

    def _said(self, sp, u, way, bad) -> str:
        """The sentence for one choice that changed, with the reason that is about it."""
        n = "form" if "form" in way else next((k for k in way if way[k] != sp.get(k)), next(iter(way)))
        left = {c.text for c in self.faults({**sp, **way})}
        why = next((c.text for c in bad if c.text not in left), None) or next((c.text for c in bad if n in c.fields), bad[0].text)
        if sum(way[k] != sp.get(k) for k in way) > 1:                 # a length and a roof
            q = [next(s for s in van_of(u).steps if s.id == v["length"]) if any(s.id == v.get("length") for s in van_of(u).steps) else None for v in (u, sp)]
            return f"Length and roof: {q[0].length:.2f} m with a{'n' if u['roof'][0] in 'aeiou' else ''} {small(dict(ROOFS)[u['roof']])}" + (f" instead of {q[1].length:.2f} m" if q[1] else "") + f": {small(why)}"
        f = self.field(sp, n)
        label = {o.id: o.label for o in f.options}
        return f"{f.label}: {small(label[way[n]])} instead of {small(label.get(sp.get(n), 'the one before'))}: {small(why)}"

    def _ways(self, sp, name, why, keep, fresh) -> list:
        ways = super()._ways(sp, name, why, keep, fresh)
        if name == "form":
            ways = [w for w in ways if (w[0] in OPEN) == (form_of(sp) in OPEN)]
        return [w for w in ways if self._stays(self._with(sp, name, w[0]), {k: v for k, v in fresh.items()})]

    def _step(self, sp, bad, keep, fresh):
        return super()._step(sp, bad, set(keep) - set(fresh), fresh)      # (in a list only what is new in it stays: ``_ways``)

    def with_design(self, sp, design_id, chosen) -> dict:
        """Another type has other steps: the nearest length and the roof of the same name stay when they were chosen by hand."""
        out = super().with_design(sp, design_id, chosen)
        f = next((f for f in self.fields(sp) if f.id == "length"), None) if design_id != sp.get("design") and str(sp.get("design", "")).startswith("van_") and module("van", sp["design"][4:]) else None
        if f is not None and "length" not in chosen and sp.get("length") not in (None, f.options[0].id):
            had = next((s.length for s in van_of(sp).steps if s.id == sp["length"]), None)
            if had is not None:
                form = form_of(out)
                out["length"] = min(van_of(out).steps, key=lambda s: (form not in s.forms, abs(s.length - had))).id
        return out

    def title(self, sp) -> str:
        lay = self.layout(sp)
        words = [van_of(sp).label]
        for n in ("form", "body", "crane", "roof", "drive", "power"):
            f = self.field(sp, n)
            if f is not None and sp.get(n) not in (None, f.options[0].id if n != "form" else "closed"):
                words += [o.label for o in f.options if o.id == sp[n] and o.id != "none"]
        return ", ".join([words[0]] + [w[:1].lower() + w[1:] for w in words[1:]] + [f"{lay.size().length:.1f} m"])


FRAME = VanFrame()


def _clear():
    for f in (_things, _fixed, _of_body, _of_crane, _every):
        f.cache_clear()
    SL.clear()
    FRAME.forget()


SHELF.changed.append(_clear)
