"""What the modules of a truck say (task 0883a; no Blender). How to write one: ``tasks/0883/TRUCK-API.md``.

A cab, an axle set, a thing on the frame, a body, a crane: one file (or a few in one file) in ``cabs/``, ``chassis/``, ``extras/``, ``bodies/`` or
``cranes/``, found by its name. No module knows another. Each says how much room it takes and where; ``truck_space.py`` hands out the places and
says in a sentence what does not fit. What holds for every vehicle put together (modules, pieces, levels, giving way) is in ``modular.py``.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Optional

from . import kit, slots as SL
from .modular import Frame, Module, Shelf, joined
from .spec import Design, Field, Number, Option, Several

SIZES = (("short_day", "Short day cab"), ("day", "Day cab"), ("long_day", "Long day cab"), ("sleeper", "Sleeper cab"), ("high", "High-roof sleeper cab"),
         ("extra_high", "Extra-high sleeper cab"), ("crew", "Crew cab"), ("low_entry", "Low-entry cab"))
GROUPS = ("Cab", *SL.GROUPS, "Axles and length", "On the frame", "Body", "Crane", "Things", "Wheels", "Condition")

# triangles: close, near, light. More is thinned out. The whole truck: 300,000, 60,000, 15,000 (tasks/0885-simple-and-detailed-vehicles.md)
BUDGET = {"cab": (120000, 25000, 6500), "wheel": (15000, 3100, 130), "body": (80000, 9000, 900), "crane": (60000, 6000, 450), "thing": (20000, 1800, 80),
          "axle": (25000, 3300, 80), "rails": (30000, 2700, 70)}
FAR = {"cab": 76, "wheel": 22, "body": 44, "crane": 24, "thing": 12, "axle": 0, "rails": 12}
BUDGET["part"], FAR["part"] = SL.LIMIT, 0                              # a part in a slot of the cab (``slots.py``)


# --------------------------------------------------------------------------------------------- what a module says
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
    behind: float = 0.0                 # metres its own air intake takes behind the back wall: what needs room there stands after it
    middle: Optional[float] = None      # … and how much of that a trailer's front needs to stay clear of, turning before a tractor's cab (an intake far out to one side does not count: the front is round there)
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
    longer: float = 0.0                 # metres its nose may be over the law's length: an elongated aerodynamic cab (Directive 96/53/EC, article 9a)
    offered: bool = False
    colour: str = "RAL 9010"
    about: str = ""
    often: float = 1.0                  # how often this type is seen
    waist: Callable = lambda v: 1.2     # the height of a two-colour line
    slots: tuple = ()                   # ``slots.Slot``: what of it can be changed for another part (tasks/0903/PARTS-API.md)
    hinges: object = field(default_factory=dict)    # {"door_fl": kit.Door(…), "cab": …}: what parts can hang on; a right door follows from the left one
    stands: Callable = None             # stands(v) -> {"door_fl": 1.0}: what is open; None = as ``v.doors`` says
    role = "cab"


@dataclass(frozen=True)
class Axles(Module):
    """An axle set. ``front`` = the steered axles from the first back; ``rear`` = ((x from the first driven rear axle, driven, steered,
    twin, lifts), …)."""
    front: tuple = (0.0,)
    front_driven: object = False        # all of the front axles, or one yes or no for each: (False, True)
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

    @property
    def pulls(self) -> tuple:
        """Which of the front axles are driven."""
        d = self.front_driven
        return tuple(d) if isinstance(d, (tuple, list)) else (bool(d),) * len(self.front)


@dataclass(frozen=True)
class Thing(Module):
    """Something on the frame, behind the cab, at the rear or on the cab."""
    where: str = "side"                 # side (left or right) | under | behind | rear | roof | front | door
    room: Callable = lambda v: 0.0      # metres it takes along the frame (side, under, behind)
    grow: str = ""                      # its own Number that is made to fit when it is automatic
    likes: float = 0.0                  # … up to this
    fills: bool = False                 # along the whole free side, over the other things (skirts, side guard): v.length says how long
    around: bool = False                # with fills: only where nothing that shuts the side hangs already (side guard)
    shuts: bool = False                 # reaches out so far that no side guard belongs in front of it (a tank, a battery box)
    slots: tuple = ()                   # at the rear: what it takes – "low" (under the frame), "middle", "floor" (the body's edge), "lamps"
    mount: str = ""                     # on the cab: which mount
    area: Callable = lambda v: ((-.3, .3, -.15, .15),)      # … and which part of it: across from, to, along from, to (metres from the middle)
    high: Callable = lambda v: 0.0      # how far it stands above the frame (behind), above its mount (roof)
    most: int = 1                       # how many of it in one list
    role = "thing"


@dataclass(frozen=True)
class Floor:
    """A body's floor, in the body's own coordinates (``truck_space.Layout.floor`` gives it on the truck). Metres and tonnes."""
    z: float                            # its upper side
    front: float                        # x of its front end
    rear: float
    width: float
    strong: tuple = ()                  # ((x, y), …): over the truck's rails and a cross beam – here a heavy thing's feet belong
    each: float = 0.0                   # tonnes one such place carries (an estimate, no calculation)
    lash: tuple = ()                    # ((x, y, z), …): where a chain or a strap is hooked in


@dataclass(frozen=True)
class Body(Module):
    """What stands on the frame. ``length``: least, most, step, usual – None = none (a fifth wheel). x = 0 its front wall, z = 0 the frame."""
    length: Optional[tuple] = (3.0, 9.6, .05, 6.2)
    high: Callable = lambda v: 1.0      # above the frame
    width: Callable = lambda v: 2.55
    over_tyres: Optional[float] = None  # metres its low side parts are above the frame, where that is so little that a lifted axle's wheels may touch them
    hangs: float = 0.0                  # metres at its rear end where it hangs down beside the frame: no wheel and nothing on the frame's sides stands there
    conditioned: bool = False           # refrigerated: 2.60 m
    least: Callable = lambda v: 2.0     # tonnes it must be able to carry to make sense
    usual: object = field(default_factory=dict)     # {"left": ("side_guard",), …}: on every truck with this body; or usual(its own choices) -> that
    floor_at: float = .255              # its loading floor above the frame (a tail lift comes up to it) when ``floor`` says nothing
    bearing: Callable = lambda v: {}    # its floor as data: {"x": (front, rear), "width", "strong_x", "strong_y"} (``Layout.floors``)
    check: Callable = lambda v, lay: ()             # what does not go with this truck (``truck_space.Layout``): ((a sentence, (choices that may give way, …)), …)
    couplings: Callable = lambda v: {}  # {"fifth_wheel": (x, y, z)} in its own coordinates
    standing: Callable = lambda v: False            # drawn as it stands at work (tipped, ramps down): the sizes for the road do not count
    reach: Callable = lambda v: 0.0     # metres it reaches behind its own length (a tailgate hanging out, ramps, a container on the ground)
    floor: Callable = lambda v: None    # where a load, or the user's own machine, stands on it -> Floor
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
# more of them in ``bodies/facts.py`` and ``cranes/facts.py``: a new one is a line ``FACTS = {name: Fact(…)}`` in a file of its own
FACTS = {
    "frame_z": "the frame's upper edge above the road", "axle_z": "the wheels' middle above the road", "tyre_r": "the tyre's outer radius",
    "tyre_w": "its width", "rim_r": "the rim's radius", "rim": "the rim's style", "tread": "the tyre's tread", "cab_back": "x of the cab's back wall",
    "cab_roof": "the cab's height above the road", "cab_width": "the cab's width", "cab_size": "short_day … crew", "bonnet": "short or long, \"\" = none", "doors": "closed or driver",
    "length": "how long to make it (things that fill a side; the rails)", "gap": "metres between the cab's back and the body or the fifth wheel",
    "free": "a cab: metres free behind its back wall, in steps of 0.1, at most 0.8",
    "front": "rails: how far they reach before the front axle", "axles_x": "rails: where the axles are", "driven": "axle, wheel: is it driven",
    "steered": "axle, wheel: is it steered", "twin": "axle, wheel: twin tyres", "springs": "axle: what it hangs on, of ``chassis/springs.KINDS``", "track": "axle: the middle of the outer wheel",
    "to_axle": "axle: metres to what drives it", "lead": "axle: is it one of the steered ones in front", "first": "axle: is it the first (under the cab)",
    "partner": "axle: metres to the middle between it and the axle it shares its springs with (0 = none)", "lifts": "axle: can it be lifted", "pusher": "axle: it stands before the driven one, the propeller shaft goes over it",
    "guards": "the mudguards' make", "hubs": "wheel: plain, caps, pointers", "motor": "rails: diesel, electric, or axle: the motors are on the axle", "wide": "how wide the body is", "bed": "the body's length", "load": "tonnes on it", "half": "a thing on the cab: half its mount's width", "deep": "… and half its size along",
    "side": "1 on the left, -1 on the right (only when the two differ in more than their side)", **SL.FACTS}


SHELF = Shelf(("chassis", "extras", "bodies", "cranes", "cab_parts", "cabs", "cabs_first"), FACTS, once=("cabs_first",))    # a cab in ``cabs`` replaces the first one
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


def cab_of(sp: dict) -> Cab:
    return module("cab", sp["design"][len("truck_"):])


def designs() -> list:
    """The cabs as designs of the kind "truck"."""
    out = []
    for c in sorted(modules("cab"), key=lambda c: c.id):
        out.append(Design("truck_" + c.id, c.label, "truck", lambda sp: FRAME.layout(sp).size(), make, version=c.version, weight=c.often, offered=c.offered, colour=c.colour, about=c.about,
                          zones=lambda sp: "fifth" not in body_of(sp).gives, waist=lambda sp: FRAME.layout(sp).waist(), couplings=lambda sp: FRAME.layout(sp).coupling(), fields=(), frame=FRAME))
    return out


# --------------------------------------------------------------------------------------------- the choices of a truck
TYRES = {  # id: (label, outer radius, width, rim radius, for): r = rim / 2 + width x its series (ETRTO: 315/80 R 22.5 = 22.5 in rim, 315 mm wide, 80 % high)
    "315/70R22.5": (.5063, .315, .2858), "315/80R22.5": (.5378, .315, .2858), "295/80R22.5": (.5218, .295, .2858), "295/60R22.5": (.4628, .295, .2858),
    "385/65R22.5": (.5360, .385, .2858), "385/55R22.5": (.4975, .385, .2858), "285/70R19.5": (.4472, .285, .2477), "245/70R17.5": (.3938, .245, .2223)}
RIMS = (("steel", "Steel, silver"), ("alloy", "Aluminium, polished"), ("painted", "Steel, in the truck's colour"), ("cover", "Smooth covers"), ("site", "Building site"), ("old", "Old, large holes"))


# the axles (task 0896b): what is seldom seen on the road has the weight 0 – it is there to be chosen, never drawn at random
SPRINGS = (("air", "Air, four bellows an axle", 5), ("steel", "Steel, parabolic leaves", 2), ("leaves", "Steel, leaves in a pack", 0), ("air_two", "Air, two bellows an axle", 0),
           ("rubber", "Rubber blocks on a walking beam", 0), ("hydraulic", "Hydraulic, with levelling", 0))
SPRINGS_FRONT = (("auto", "As usual for the rear ones", 1), ("steel", "Steel, parabolic leaves", 0), ("leaves", "Steel, leaves in a pack", 0), ("air", "Air", 0), ("independent", "Independent wheels, double arms", 0),
                 ("hydraulic", "Hydraulic, with levelling", 0))
FINAL = (("auto", "As usual for this truck", 1), ("single", "Single reduction, large housing", 0), ("hub", "Hub reduction, planet gears", 0), ("electric", "Electric, motors on the axle", 0))
LOCKS = (("rear", "On the rear axles", 1), ("all", "On all driven axles", 0), ("none", "None", 0))


@lru_cache(None)
def _options(role: str) -> tuple:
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
             one("springs", "Springs at the rear", SPRINGS, "Axles and length"),
             one("springs_front", "Springs in front", SPRINGS_FRONT, "Axles and length"),
             one("final_drive", "Driven axles", FINAL, "Axles and length"),
             one("locks", "Differential locks", LOCKS, "Axles and length"),
             Number("load", "Load", 0.0, 30.0, .5, "t", False, "Axles and length"),
             one("permit", "Wide or long load", (("no", "No", 1), ("yes", "Yes, with a permit", 0)), "Axles and length")]
    on = [some("left", "On the left", "side", "On the frame"), some("right", "On the right", "side", "On the frame"),
          some("behind", "Behind the cab", "behind", "On the frame"), some("rear", "At the rear", "rear", "On the frame")]
    body = [one("body", "Body", _options("body"), "Body")]
    crane = [one("crane", "Crane", (("none", "None", 9), *_options("crane")), "Crane")]
    things = [some("roof", "On the roof", "roof", "Things"), some("front", "At the front", "front", "Things"), some("side", "On the cab's sides", "door", "Things")]
    wheels = [one("tyre", "Tyres", [(t, t) for t in TYRES], "Wheels"), one("tread", "Tread", (("road", "Road"), ("site", "Building site", .3), ("winter", "Winter", .3)), "Wheels"),
              one("rim", "Rims", RIMS, "Wheels"), one("hubs", "Wheel nuts", (("plain", "Plain", 6), ("caps", "Bright caps", 2), ("pointers", "Yellow pointers", 2)), "Wheels"), one("guards", "Mudguards", (("three", "Plastic, three pieces", 6), ("round", "Plastic, one round piece", 2), ("metal", "Sheet metal, flat on top", 1)), "Wheels"), one("twins", "Rear tyres", (("twin", "Twin", 9), ("single", "Single", .3), ("wide", "Wide single", .6)), "Wheels")]
    last = [one("doors", "Doors", (("closed", "Closed", 1), ("driver", "Driver's door open", 0)), "Condition")]
    return tuple(head), tuple(frame), tuple(on), tuple(body), tuple(crane), tuple(things), tuple(wheels), tuple(last)


def body_of(sp: dict) -> Body:
    return module("body", sp.get("body")) or modules("body")[0]


def crane_of(sp: dict) -> Optional[Crane]:
    return module("crane", sp.get("crane"))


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
    return (Field("crane_at", "Crane's place", tuple(Option(p, names[p], 1) for p in m.places), True, "Crane"), *(replace(f, id="crane_" + f.id, group="Crane") for f in m.fields))


PULLED = Field("front_drive", "Front wheels", (Option("none", "Not driven", 1), Option("hydraulic", "Oil motors in the hubs", 0)), True, "Axles and length")
LIFTED = Field("lift_axle", "Lifting axle", (Option("down", "Down", 5), Option("up", "Up", 1)), True, "Axles and length")


def fields(sp: dict) -> tuple:
    head, frame, on, body, crane, things, wheels, last = _fixed(sp["design"][len("truck_"):])
    c = crane_of(sp)
    A = module("axles", sp.get("axles") or next(f for f in frame if f.id == "axles").options[0].id)
    frame = (*frame, PULLED) if A is not None and not A.front_driven else frame
    frame = (*frame, LIFTED) if A is not None and any(a[4] for a in A.rear) else frame
    return (*head, *SL.fields(SHELF, cab_of(sp), sp), *frame, *on, *body, *_of_body(body_of(sp).id), *crane, *(_of_crane(c.id) if c else ()), *things, *wheels, *last)


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole truck as one model."""
    lay = FRAME.layout(sp)
    return joined(lay.pieces(), lay.axle_list(), level, split, BUDGET)


class TruckFrame(Frame):
    most = (60000, 8000)                                    # normal, traffic: ``bake.model`` (the cabs of 0883b – d draw 6,400 for traffic, a real tipper 900)
    shelf = SHELF
    limits = (BUDGET, FAR)
    order = ("side", "front", "roof", "rear", "behind", "right", "left", "load", "overhang", "wheelbase", "height", "locks", "front_drive", "final_drive", "springs_front", "springs", "tyre", "twins", "body_length", "crane_at",
             "axles", "crane", "bonnet", "cab", "body", "permit")
    size_fields = ("body_length", "body_height", "wheelbase", "overhang", "body_width", "roof", "crane", "cab", "body", "rear", "crane_at", "behind", "axles", "front", "bumper", "deflectors")
    lead = ("body", "crane", "cab", "axles")
    prefixes = ("body", "crane", *SL.SLOTS)

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        from .truck_space import Layout
        return Layout(sp)

    def unlike(self, sp, name, a, b) -> float:
        if name in SL.SLOTS:
            return SL.unlike(name, b)
        x, y = module(name, a), module(name, b)
        if x is None or y is None:
            return 9.0 if name == "crane" else 0.0                    # no crane at all comes last
        if name == "axles":                                           # more axles before fewer
            return abs(y.count - x.count) * 2 + (y.count < x.count) + (sum(x.pulls) != sum(y.pulls)) + 1 / (1 + y.weight)
        return len(set(x.gives) ^ set(y.gives)) if name == "body" else 0.0

    def title(self, sp) -> str:
        more = [next((o.label for o in f.options if o.id == sp.get(f.id)), "") for f in fields(sp) if f.sort == "one" and f.id in ("cab", "axles", "body", "crane") and sp.get(f.id) != "none"]
        return ", ".join([cab_of(sp).label] + [m if m[:1].isdigit() else m[:1].lower() + m[1:] for m in more if m])


FRAME = TruckFrame()


def _clear():
    for f in (_options, _things, _fixed, _of_body, _of_crane):
        f.cache_clear()
    SL.clear()
    FRAME.forget()


SHELF.changed.append(_clear)
