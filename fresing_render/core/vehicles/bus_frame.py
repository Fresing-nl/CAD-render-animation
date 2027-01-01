"""What the modules of a bus or coach say (task 0888a; no Blender). How to write one: ``tasks/0888/BUS-API.md``.

A bus is put together like a truck and a van: modules found by their name, places handed out by ``bus_space.py``, a sentence for what does not
fit. What holds for every vehicle is in ``modular.py``.

What is its own here: the **side** is laid out in bands (panels below, glass above) of equal bays between doors and wheel arches; a length is a
**step** of the wheelbase, nose and tail stay as they are; a longer bus has more bays and more rows of seats, never wider ones; a bus that bends
is two or three **bodies** with a bellows between them.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable

from . import bus_open as O, kit, spec as SP, truck_frame as TF
from .modular import Frame, Module, Shelf, first, joined, shown, small
from .spec import entry, Design, Field, Number, Option, Several, Text

SLOTS = ("front", "middle", "second", "rear")           # where a door can be: before the first axle, between the axles, in the rear half before its axle, behind the last axle
DOORS = (("front", "Front only", ("front",)), ("front_middle", "Front and middle", ("front", "middle")), ("front_rear", "Front and behind the rear axle", ("front", "rear")),
         ("three", "Front, middle and behind the rear axle", ("front", "middle", "rear")), ("half", "Front, middle and in the rear half", ("front", "middle", "second")),
         ("four", "Front, middle and two in the rear half", ("front", "middle", "second", "rear")))
LEAVES = (("double", "Two leaves"), ("single", "One leaf"))
TRAFFIC = (("right", "On the right"), ("left", "On the left"))
PANES = (("glazed", "Windows all round"), ("rear_closed", "Closed behind the last axle"), ("closed", "Closed sides"))
WAYS_OUT = (("usual", "Some open outwards"), ("hammer", "With hammers only"))
ENERGY = {"roof": "On the roof", "rear": "In the rear", "floor": "Under the floor"}
THIRD = (("steered", "Steered"), ("fixed", "Not steered"))
DRIVEN = (("rear", "The third axle"), ("both", "The second and the third axle"))
PERMIT = (("any", "Any road"), ("own", "Its own route, with a permit"))
RIMS = (("steel", "Steel"), ("cover", "Wheel covers"), ("alloy", "Aluminium"), ("old", "Steel, old"))
BUMPERS = (("parts", "In parts, painted"), ("dark", "Dark"), ("body", "In the colour of the bus"), ("strips", "Painted, with rubber strips"))
SHELLS = (("black", "Black"), ("body", "In the colour of the bus"))
SIGNS = (("amber", "Amber"), ("white", "White"), ("green", "Green"))
LETTERS = " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,-'!?/+&():ßäëïöüáéíóúàèìòùâêîôûåãõñçčšžøÄËÏÖÜÁÉÓÀÈÂÊÔÅÇØ"      # there are lamps for these (``bus_letters.py``)
PAINTED = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789- "
PEOPLE = (("none", "Nobody"), ("driver", "The driver alone"), ("some", "Some seats taken"), ("half", "Half full"), ("full", "Full, people standing too"))
CURTAINS = (("open", "Curtains, drawn open"), ("none", "None"))
OPEN = (("closed", "Closed"), ("front", "Front door open"), ("all", "All doors open"))
ARCH = .14                              # metres a wheel arch takes beyond the tyre
GROUPS = ("Bus", "Doors", "Windows", "Drive", "On the roof", "Inside", "Outside", "Signs", "Wheels", "Condition", "What stands open")

# triangles: close, near, light. The whole bus: 300,000, 60,000, 6,000; one that bends or has two decks: 400,000 at Close-up (tasks/0888-…)
BUDGET = {"whole": (300000, 60000, 6000), "front": (50000, 11000, 700), "rear": (25000, 9500, 700), "side": (5000, 560, 86), "door": (12000, 2400, 70), "roof": (2500, 160, 16), "floor": (1200, 90, 16), "seat": (2600, 420, 36),
          "sign": (4000, 4000, 2), "room": (14000, 2600, 60), "wheel": (10000, 1800, 120), "axle": (8000, 700, 24), "thing": (16000, 900, 90), "inside": (8000, 900, 60), "joint": (20000, 2200, 160), "person": (2500, 280, 36), "hull": (0, 0, 0)}
FAR = {"person": 0, "hull": 12, "wheel": 24, "thing": 12, "front": 0, "rear": 0, "side": 0, "door": 0, "roof": 0, "floor": 0, "seat": 0, "axle": 0, "inside": 0, "sign": 0, "room": 0, "joint": 12}


# --------------------------------------------------------------------------------------------- a bus type
@dataclass(frozen=True)
class Step:
    """One length as sold. ``axles`` = metres from the first axle back to each other one, ``joints`` = to the middle of each bellows. With three
    axles and no joint the last one only carries."""
    id: str                             # "l1", "l2", …: never changes
    length: float
    axles: tuple
    joints: tuple = ()


@dataclass(frozen=True)
class Band:
    """One strip of the side from front to rear, filled with bays of ``widths`` (the first is the usual one, the others fill up)."""
    id: str                             # "lower", "glass", "upper", …
    z0: float
    z1: float
    widths: tuple
    glass: tuple = ()                   # the pane in it: from, to (metres above the road); () = a panel
    between: str = ""                   # another panel between the first and the last axle ("flap" = a luggage flap)
    fill: bool = False                  # its bays follow doors and wheels, as on a city bus: every stretch in bays of ``widths[0]``, the last one takes what is over; the lowest band's joints lie under the windows' (half to one and a half as long), no post is left
    arches: bool = False                # windows of a coach: they also meet over the edges of the wheel arches (the front edge of the first arch excepted: one long pane runs over it)


@dataclass(frozen=True)
class Level:
    """How high things are in a bus: one choice of "Floor" (metres above the road, not kneeling)."""
    label: str
    bands: tuple                        # from below: each begins where the last one ends
    roof: float                         # the roof itself, without what stands on it
    floor: float                        # the aisle
    floor_rear: float = 0.0             # the aisle behind the second door; 0 = the same
    up: float = 0.0                     # there the bands' edges stand this much higher
    seats: float = .15                  # the platform the seats stand on, above the aisle
    ceiling: float = 2.35               # above the aisle
    step: float = .32                   # the first step
    driver: float = .31                 # the driver's floor
    clear: float = 2.52                 # a door's upper edge, above the road
    clear_rest: float = 0.0             # … of the other doors; 0 = the same
    upper: float = 0.0                  # the floor of the upper deck; 0 = one deck
    standing: float = 0.0               # people standing for every metre inside
    tags: tuple = ()                    # "low" | "entry" | "high", "decks"
    fairing: float = 0.0                # the painted edge along both sides stands this much above the roof: what stands on the roof lies between them

    @property
    def skirt(self) -> float:
        return self.bands[0].z0

    @property
    def edge(self) -> float:
        return self.bands[-1].z1


@dataclass(frozen=True)
class Bus(Module):
    """A bus type = a design of the kind "bus", ``bus_<id>``."""
    kin: tuple = ()                     # what fits it: a front with ``fits=("city",)`` goes on every type whose ``kin`` has "city"
    steps: tuple = ()
    levels: dict = field(default_factory=dict)      # {"low": Level(…), …}
    ahead: float = 2.80                 # its nose before the first axle
    width: float = 2.55
    doors: tuple = ("front_middle",)    # of ``DOORS``
    leaves: tuple = ("double", "single")            # of the front door
    widths: dict = field(default_factory=lambda: {"single": .85, "double": 1.40})       # a door, its frame counted
    rest: str = "double"                # the other doors
    near_axle: float = .40              # the second door ends this far before the next wheel arch …
    slack: float = .40                  # … or up to this much elsewhere, so that no bay is cut
    tyre: tuple = (.480, .275, .2858)   # outer radius, width, rim radius
    arch: float = ARCH                  # metres a wheel arch takes beyond the tyre
    track: tuple = (1.05, .925, 1.055)  # the middle of the left wheel: front, driven (between the twin ones), third
    rims: tuple = ("steel", "cover")
    pitch: float = .75                  # from seat row to seat row
    back_row: int = 1                   # seats more in the last row
    kerb: float = 11.0                  # tonnes empty at ``kerb_at`` metres with a diesel engine, seats and glass counted
    kerb_at: float = 12.1
    per_metre: float = .75
    person: float = .068                # tonnes
    usual: dict = field(default_factory=dict)       # what a new one has: {"length": "l3", "power": "battery", "at_rear": ("ski_box",)}
    offered: bool = False
    colour: str = "RAL 9016"
    about: str = ""
    often: float = 1.0
    build: str = ""                     # how its sides are made: "" (worked out from the belt), "coach" | "city" (two decks), "riveted" | "ribbed" (old ones: panes in frames)
    role = "bus"

    def __post_init__(self):
        if self.asks or self.make:
            raise ValueError(f"bus '{self.id}': a type draws nothing itself, its front, rear, bays and doors do")


# --------------------------------------------------------------------------------------------- its parts
@dataclass(frozen=True)
class _Part(Module):
    fits: tuple = ()                    # words of ``Bus.kin``: one of them must be there; () = every type
    not_for: tuple = ()                 # … none of these
    opens: tuple = ()                   # what opens on it: ``bus_open.Opens``


@dataclass(frozen=True)
class Front(_Part):
    """Screen, front panel, lamps, corners. x = 0 where the sides begin, z = 0 the road; it reaches ``deep`` forward. ``sign`` = where its destination is
    written: ((the middle, where it looks, up), metres wide, metres from lamp to lamp); ``number`` = the bus's number: ((as the sign), metres high). ``arm`` = where a mirror's
    arm is bolted on, on the left: (x, y, z); () = near the upper corner. Each of the three may be a function of the ``Level``."""
    deep: float = .45
    arm: tuple = ()
    sign: tuple = ()
    number: tuple = ()
    role = "front"


@dataclass(frozen=True)
class Rear(_Part):
    """Rear wall with its lamps. x = 0 where the sides end; it reaches ``deep`` back. ``sign`` (the line's number only) and ``number`` as on a front."""
    deep: float = .40
    sign: tuple = ()
    number: tuple = ()
    role = "rear"


@dataclass(frozen=True)
class Side(_Part):
    """A bay of the left side: x = 0 its front end, to -v.length; from v.z0 to v.z1 above the road; the outer face at y = v.half. The role "panel"."""
    role = "panel"


@dataclass(frozen=True)
class Window(_Part):
    """A bay with a pane, as ``Side``; ``v.pane``: glazed, closed, emergency."""
    role = "window"


@dataclass(frozen=True)
class Door(_Part):
    """A door with what is under and over it, as a ``Side``; ``v.leaves`` 1 or 2, ``v.step`` … ``v.clear`` = its opening."""
    role = "door"


@dataclass(frozen=True)
class Power(_Part):
    """What drives it, and where its energy is. ``places``: of ``ENERGY``; ``brings`` = the things on the roof when it is there."""
    places: tuple = ()
    brings: tuple = ()
    law: float = 0.0                    # tonnes more that Directive 96/53/EC allows on an articulated bus
    role = "power"


@dataclass(frozen=True)
class Seat(_Part):
    """Two seats side by side on the left: x = 0 the front end of their room, y = 0 the bus's middle, z = 0 the platform."""
    people: int = 2
    aisle: float = .30                  # half the aisle
    role = "seat"


@dataclass(frozen=True)
class Mirror(_Part):
    """Both mirrors or cameras. x = 0 the front face, y = 0 the middle, z = 0 the road."""
    role = "mirror"


@dataclass(frozen=True)
class Thing(TF.Thing):
    """Something on, in or at a bus. ``where``: roof | rear | front | side | inside. (``room``, ``grow``, ``likes``, ``high``, ``most``,
    ``slots`` mean the same as on a truck.) On the roof: x = 0 its front end, z = 0 the roof."""
    where: str = "roof"
    mount: str = "middle"               # on the roof: front | middle | rear = where it would rather be; inside: "door" = opposite the second door, "rear"
    wide: Callable = lambda v: 1.9      # on the roof
    tall: Callable = lambda v: .8       # on the side: the height of the panel it needs
    fits: tuple = ()
    not_for: tuple = ()
    seats: int = 0                      # inside: rows of seats that belong to it, looking at one another (a table corner: 2)
    each: bool = False                  # on the roof: every body may have ``most`` of it
    opens: tuple = ()                   # ``bus_open.Opens``


@dataclass(frozen=True)
class Shape(Module):
    """What every bus has: roof, floor, arch, post, driver_side, driver, aisle, axle, wheel, bellows, turntable, hull, sign, number, and the rooms behind what
    opens. There is one of each."""
    opens: tuple = ()
    role = "shape"


# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    "length": "metres along the bus: a bay, a door, a section of roof or floor, a bellows; front and rear: how deep they are", "z0": "a bay's lower edge above the road", "z1": "… its upper edge",
    "glass": "the pane's lower and upper edge, () = none", "pane": "glazed, closed, emergency, sign (a sign behind it says where the bus goes)", "place": "front (before the first axle), middle (between the axles), rear (behind the last)",
    "half": "half the bus's width", "skirt": "the side's lower edge", "edge": "the side's upper edge: here the roof begins", "roof_z": "the roof above the road", "fairing": "the edge along both sides stands this much above the roof", "bands": "((from, to, glass from, glass to), …) of the side it meets",
    "leaves": "a door's leaves: 1 or 2", "step": "the first step above the road", "clear": "a door's upper edge", "open": "is this door open", "floor_z": "the floor under it", "box": "a wheel arch: the box over the wheel inside begins this far from the middle, 0 = the floor lies above it", "stand": "a seat: how far below its platform the floor is, -1 = the bench sits on the box over a wheel", "ceiling": "the ceiling above that floor", "under": "the lower edge of the floor's box",
    "decks": "1 or 2", "upper_z": "the upper deck's floor, 0 = none", "driver_z": "the driver's floor", "power": "diesel, gas, hybrid, battery, hydrogen", "energy_at": "roof, rear, floor, \"\" = in a tank", "side": "1 left, -1 right",
    "tyre_r": "the tyre's outer radius", "tyre_w": "its width", "rim_r": "the rim's radius", "rim": "the rim's style", "tread": "the tyre's tread", "twin": "two tyres on each side", "driven": "is this axle driven",
    "steered": "… steered", "track": "the middle of the wheel", "axle_z": "the wheels' middle above the road", "arch_r": "the wheel arch's radius", "outline": "hull: ((from x, to x, from z, to z, material), …) of the door side", "wheels": "hull: ((x, tyre's radius, rim's radius), …)", "ends": "hull: has it the bus's front, has it a rear window",
    "row_pitch": "a seat: metres from row to row", "style": "how the inside looks: city, regional, coach, old", "rise": "how far a step, a footrest or the platform of the seats stands above the floor", "what": "a pole: button, reader, bare", "who": "a person: 0 – 7 seated, 10 – 15 standing, 20 the driver",
    "bumper": "how the bumpers look: parts, dark, body, strips", "shell": "mirrors: black, body", "sweep": "a coach's side: how high the black of its front ends at the front of this bay, 0 = none here", "vent": "the engine breathes through this bay", "last": "the last window of a coach's side: its black ends in a slant", "build": "how the sides are made (``Bus.build``)", "fore": "two decks: the black round the front reaches this far back into the panel between the decks, 0 = not here",
    "hole": "the upper deck: the opening over the stairs, ((from x, to x), …) on the driver's side", "foot": "mirrors: where an arm is bolted on, x from the front face", "room": "a room behind a cover: from x, to x, from y, to y, from z, to z", "nth": "… the how manieth of its kind (batteries: how many packs)",
    "words": "what is written there", "plane": "where: its middle, where it looks, up", "wide": "metres at most", "high": "metres of a capital", "pitch": "metres from lamp to lamp", "sign_colour": "amber, white, green",
    "lamp": "the sign's name among the lamps", **O.FACTS}

SHELF = Shelf(("buses", "bus_parts", "bus_inside"), FACTS)
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


def bus_of(sp: dict) -> Bus:
    return module("bus", sp["design"][len("bus_"):])


def suits(m, t: Bus) -> bool:
    """Is this part made for that type?"""
    return (not m.fits or bool(set(m.fits) & set(t.kin))) and not set(m.not_for) & set(t.kin)


def designs() -> list:
    """The bus types as designs of the kind "bus"."""
    return [Design("bus_" + t.id, t.label, "bus", lambda sp: FRAME.layout(sp).size(), make, version=t.version, weight=t.often, offered=t.offered, colour=t.colour, about=t.about, zones=lambda sp: False,
                   waist=lambda sp: FRAME.layout(sp).waist(), couplings=lambda sp: FRAME.layout(sp).coupling(), fields=(), frame=FRAME, pose=lambda sp: FRAME.layout(sp).shares()) for t in sorted(modules("bus"), key=lambda t: t.id)]


# --------------------------------------------------------------------------------------------- the choices of a bus
def step_label(s: Step) -> str:
    n = len(s.axles) + 1
    kind = f", {('', 'one joint', 'two joints')[len(s.joints)]}" if s.joints else ", three axles" if n == 3 else ""
    return f"{s.length:.2f} m, wheelbase {s.axles[0]:.2f} m{kind}"


def step_of(sp: dict) -> Step:
    t = bus_of(sp)
    v = sp.get("length")
    return next((s for s in t.steps if s.id == v), None) or next(s for s in t.steps if s.id == t.usual.get("length", t.steps[0].id))


@lru_cache(None)
def _choices(i: str, role: str) -> tuple:
    """The parts of a role that suit a type, its usual one first."""
    t = module("bus", i)
    got = [m for m in modules(role) if suits(m, t)]
    return tuple(sorted(got, key=lambda m: m.id != t.usual.get(role)))


@lru_cache(None)
def _things(i: str, where: str) -> tuple:
    t = module("bus", i)
    return tuple(Option(m.id, m.label, m.weight, m.fields) for m in modules("thing") if m.where == where and suits(m, t))


def _pick(t: Bus, n: str, label: str, names, ids, group: str, shape=True, weights=None) -> Field:
    words, lead = {q[0]: q[1] for q in names}, t.usual.get(n)
    return Field(n, label, tuple(sorted((Option(i, words[i], (weights or {}).get(i, 1.0)) for i in ids), key=lambda o: o.id != lead)), shape, group)


@lru_cache(None)
def _fields(i: str, step: str, power: str, *parts, floor: str = "") -> tuple:
    """The choices there are: they depend on the type, its floor (flaps for luggage only where there is room below), how many axles and joints this length has, and the parts with choices of their own."""
    t = module("bus", i)
    s = next(q for q in t.steps if q.id == step)

    def part(role, label, group, more=()):
        ms = _choices(i, role)
        return Field(role, label, (*(Option(m.id, m.label, m.weight) for m in ms), *more), True, group)

    def own(role, group):
        m = module(role, parts[("front", "rear", "power", "seat").index(role)])
        return [_named(f, role, group) for f in m.fields] if m is not None else []

    def some(n, label, where, group):
        return Several(n, label, _things(i, where), True, group)
    patterns = [q for q in DOORS if q[0] in t.doors]
    p, arch = module("power", power), t.tyre[0] + t.arch
    lo = math.ceil(arch * 20 - 1e-6) / 20                             # between the wheel arches, for the narrowest door
    hi = round(lo + math.floor((s.axles[0] - arch - t.widths["single"] - lo) * 20 + 1e-6) / 20, 2)
    out = [_pick(t, "length", "Length", [(q.id, step_label(q)) for q in t.steps], [q.id for q in t.steps], "Bus"), _pick(t, "floor", "Floor", [(n, q.label) for n, q in t.levels.items()], list(t.levels), "Bus"),
           part("front", "Front", "Bus"), *own("front", "Bus"), part("rear", "Rear", "Bus"), *own("rear", "Bus"), _pick(t, "traffic", "Traffic drives", TRAFFIC, ("right", "left"), "Bus", weights={"right": 1.0, "left": 0.0})]
    if any(q.length > 18.75 for q in t.steps):
        out.append(_pick(t, "permit", "Where it drives", PERMIT, ("any", "own"), "Bus", False, {"any": 1.0, "own": .1}))
    out += [_pick(t, "doors", "Doors", patterns, t.doors, "Doors"), _pick(t, "door_1", "Front door", LEAVES, t.leaves, "Doors"),
            _pick(t, "door_more", "The other doors", LEAVES, (t.rest, "single" if t.rest == "double" else "double"), "Doors", weights={t.rest: 5.0}),
            part("door", "How they open", "Doors"), Number("door_2_at", "Second door, behind the first axle", lo, hi, .05, "m", True, "Doors"),
            part("window", "Side windows", "Windows"), _pick(t, "panes", "Glass", PANES, [q[0] for q in PANES], "Windows", weights={"glazed": 12, "rear_closed": 1.5, "closed": 0}),
            _pick(t, "way_out", "Emergency windows", WAYS_OUT, [q[0] for q in WAYS_OUT], "Windows"),
            part("power", "Power", "Drive"), *own("power", "Drive")]
    if p is not None and p.places:
        out.append(_pick(t, "energy_at", "Where its energy is", list(ENERGY.items()), [q for q in p.places if q != "floor" or any("high" in n.tags for n in t.levels.values())], "Drive"))
    if s.joints:
        out.append(_pick(t, "driven", "Driven", DRIVEN, [q[0] for q in DRIVEN], "Drive", False))
    elif len(s.axles) > 1:
        out.append(_pick(t, "third", "Third axle", THIRD, [q[0] for q in THIRD], "Drive", False))
    ends = [module(r, parts[k]) for r, k in (("front", 0), ("rear", 1))]
    drawn = [*ends, *modules("shape"), *(panel_of(i, b.between) for n, q in t.levels.items() if n == floor or floor not in t.levels for b in q.bands[:1]), *(module("thing", o.id) for o in _things(i, "roof"))]
    more = [Text("sign", "Destination sign", 24, "Signs", letters=LETTERS, shape=True, blank=True), _pick(t, "sign_colour", "Its lamps", SIGNS, [q[0] for q in SIGNS], "Signs", True, {"amber": 1.0, "white": .3, "green": .1}),
            Text("number", "Number of the bus", 8, "Signs", letters=PAINTED + PAINTED.lower().strip(" -0123456789"), shape=True, blank=True)]
    if any("bumper" in m.asks for m in ends if m is not None):
        more.insert(0, _pick(t, "bumper", "Bumpers", BUMPERS, [q[0] for q in BUMPERS], "Outside", True, {"parts": 5.0, "dark": 1.0, "body": 1.0, "strips": .5}))
    stands = {o.id for m in drawn if m is not None for o in m.opens}
    wide = [Number(O.fact(n), label, 0, 100, 5, "%", True, "What stands open") for n, label in O.WHAT.items() if n in stands]
    out += [some("on_roof", "On the roof", "roof", "On the roof"), part("seat", "Seats", "Inside", (Option("none", "None", .02),)), *own("seat", "Inside"), Number("pitch", "From seat to seat", .68, 1.00, .01, "m", True, "Inside"),
            some("inside", "Inside", "inside", "Inside"), *((_pick(t, "curtains", "Curtains", CURTAINS, [q[0] for q in CURTAINS], "Inside"),) if "coach" in t.kin else ()),
            _pick(t, "people", "People", PEOPLE, [q[0] for q in PEOPLE], "Inside", weights={"none": 3.0, "driver": 2.0, "some": 2.0}), part("mirror", "Mirrors", "Outside"), _pick(t, "mirror_shell", "Their housings", SHELLS, [q[0] for q in SHELLS], "Outside", True, {"black": 4.0, "body": 1.0}), some("at_rear", "At the rear", "rear", "Outside"), some("at_front", "At the front", "front", "Outside"),
            some("at_side", "Along the sides", "side", "Outside"), *more, _pick(t, "rim", "Rims", RIMS, t.rims, "Wheels"), _pick(t, "open", "Doors now", OPEN, [q[0] for q in OPEN], "Condition", weights={"closed": 1.0, "front": 0.0, "all": 0.0}), *wide]
    return tuple(f for f in out if f.sort in ("number", "text") or f.options)


def panel_of(i: str, what: str):
    """The panel below a type's windows: a luggage flap where it has them, else its own."""
    ms = _choices(i, "panel")
    return next((m for m in ms if m.id == what), None) or next(m for m in ms if m.id != "flap")


def _named(f, role, group):
    return replace(f, id=f"{role}_{f.id}", group=group)


def part_of(sp: dict, role: str):
    """The front, rear, power, seat … chosen, else the usual one; None = no seats."""
    ms = _choices(sp["design"][len("bus_"):], role)
    v = sp.get(role)
    if role == "seat" and v == "none":
        return None
    return next((m for m in ms if m.id == v), ms[0] if ms else None)


def fields(sp: dict) -> tuple:
    i = lambda m: m.id if m is not None else ""                                                     # noqa: E731
    p = i(part_of(sp, "power"))
    basic = _fields(sp["design"][len("bus_"):], step_of(sp).id, p, i(part_of(sp, "front")), i(part_of(sp, "rear")), p, i(part_of(sp, "seat")), floor=v if (v := sp.get("floor")) and isinstance(v, str) else next(iter(bus_of(sp).levels)))
    if sp.get("quality") == "full" and FRAME.full(sp):
        from .bus_inside._full import controls
        return basic + controls(sp)
    return basic


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole bus as one model."""
    lay = FRAME.drawn(sp, split)
    ps = lay.full_pieces() if level == "full" else lay.pieces()
    m = joined([p for p in ps if p.kind != "hull"], lay.axle_list(), level, split, BUDGET)
    m.boxes = [q for p in lay.pieces() if p.kind == "hull" for q in p.module.make(p.v.at("near", False)).boxes]
    return m


class _Parts:
    """A bus in parts: its covers are shut (``Layout.shares`` says how far each one goes), and what is behind them is there."""
    def __init__(self, lay):
        self.lay = lay

    def full_pieces(self):
        return self.lay.full_pieces(True)

    def __getattr__(self, name):
        return getattr(self.lay, name)

    def pieces(self) -> list:
        return self.lay.pieces(True)


class BusFrame(Frame):
    @staticmethod
    def full(sp):
        return sp.get("design") in ("bus_city", "bus_coach")

    shelf = SHELF
    limits = (BUDGET, FAR)
    order = ("people", "curtains", "at_side", "at_front", "at_rear", "inside", "open", "rim", "mirror", "way_out", "window", "panes", "on_roof", "door_2_at", "door", "door_more", "door_1", "third", "driven", "energy_at",
             "rear", "front", "doors", "power", "permit", "floor", "length", "pitch", "seat", "traffic")
    size_fields = ("at_rear", "at_front", "on_roof", "length", "floor")
    lead = ("length", "floor", "power")
    prefixes = ("front", "rear", "power", "seat")

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        from .bus_space import Layout
        return Layout(sp)

    def drawn(self, sp, split=False):
        return _Parts(self.layout(sp)) if split else self.layout(sp)

    def unlike(self, sp, name, a, b) -> float:
        if name == "length":                                          # the nearest length first; one that bends is another bus
            s = {q.id: q for q in bus_of(sp).steps}
            return abs(s[a].length - s[b].length) + 9.0 * (len(s[a].joints) != len(s[b].joints)) if a in s and b in s else 99.0
        if name == "doors":                                           # one door less, or one more
            n = {q[0]: len(set(q[2])) for q in DOORS}
            return abs(n.get(a, 0) - n.get(b, 0)) + .1 * (n.get(b, 0) > n.get(a, 0))
        return 0.0

    def settle(self, sp, before) -> dict:
        """What the drive brings onto the roof is there, also in a list made by hand."""
        out = super().settle(sp, before)
        v, power, energy = out.get("on_roof"), part_of(out, "power"), out.get("energy_at") if self.field(out, "energy_at") is not None else ""
        f = self.field(out, "on_roof")
        if f is not None and power is not None and energy in ("roof", "") and isinstance(v, (list, tuple)) and f.takes(v):
            more = [i for i in power.brings if f.option(i) is not None and i not in [entry(e)[0] for e in v]]
            if more and f.takes([*more, *v]):
                out["on_roof"] = [*more, *v]
        return out

    def _ways(self, sp, name, why, keep, fresh) -> list:
        """Too heavy: fewer rows of seats before no seats at all."""
        out = super()._ways(sp, name, why, keep, fresh)
        f = self.field(sp, name)
        if name == "pitch" and f is not None and name not in keep:
            now = sp.get("pitch") or bus_of(sp).pitch
            out += [(v, f"{f.label}: {v:g} {f.unit} instead of {now:g} {f.unit}, so fewer seats: {small(why)}") for k in range(1, 40) if f.takes(v := round(now + .05 * k, 2))]
        return out

    def _lost(self, sp, t, choices, other) -> list:
        out = super()._lost(sp, t, choices, other)
        for f in self.fields(sp):                                     # (three frames: "3 x advertising frame do not go")
            v = sp.get(f.id)
            now = [json.dumps(entry(e)) for e in t.get(f.id) or ()] if f.sort == "several" and isinstance(t.get(f.id), (list, tuple)) else []
            if f.sort == "several" and v and f.takes(v) and all(json.dumps(entry(e)) in now for e in v):
                out = [q for q in out if not q.startswith(f"{f.label}: {shown(f, v)} ")]              # (there is more now, nothing went)
            elif f.sort == "several" and v and f.takes(v) and len(v) > 1:
                names = [small(f.option(entry(e)[0]).label) for e in v]
                said = " and ".join(f"{names.count(n)} x {n}" if names.count(n) > 1 else n for n in dict.fromkeys(names))
                for a, b in ((" does not go", " do not go"), (" is not kept", " are not kept")):
                    out = [q.replace(shown(f, v) + a, said + b) for q in out]
        return out

    def _quiet(self, sp, out, choices, said) -> list:
        """What was chosen by hand and is another now, when no sentence names it yet."""
        now, more = {f.id: f for f in self.fields(out)}, []
        for f in self.fields(sp):
            a, b, g = sp.get(f.id), out.get(f.id), now.get(f.id)
            if f.id in choices or a is None or a == b or a == first(f) or not f.takes(a) or any(q.startswith((f.label + ":", f.label + " follows")) for q in said):
                continue
            if f.sort == "several" and g is not None:
                left = [json.dumps(entry(e)) for e in b] if isinstance(b, (list, tuple)) else []
                gone = [o.label for o in (f.option(entry(e)[0]) for e in a if json.dumps(entry(e)) not in left) if not any(q.startswith((o.label + " went", o.label + ":")) for q in said)]
                more += [f"{f.label}: {small(n)} went" for n in dict.fromkeys(gone)]
            elif f.sort == "number" and b is None:
                more.append(f"{f.label}: not {shown(f, a)} any more")
            elif g is None or b is None:
                more.append(f"{f.label}: this bus does not have that choice")
            elif shown(f, a) != shown(g, b):
                more.append(f"{f.label}: {shown(g, b)} instead of {shown(f, a)}")
        return more

    def with_design(self, sp, design_id, chosen) -> dict:
        """Another type has other steps: the nearest length stays when it was chosen by hand."""
        out = super().with_design(sp, design_id, chosen)
        was = str(sp.get("design", ""))
        if "length" not in chosen and design_id != was and was.startswith("bus_") and module("bus", was[4:]):
            old = bus_of(sp)
            had = next((s for s in old.steps if s.id == sp.get("length")), None)
            if had is not None and had.id != old.usual.get("length", old.steps[0].id):
                out["length"] = min(module("bus", design_id[4:]).steps, key=lambda s: (len(s.joints) != len(had.joints), abs(s.length - had.length))).id
                out = {**out, **{f.id: first(f) for f in self.fields(out) if f.id not in out}}
        there = {f.id for f in self.fields(out)}
        return {n: v for n, v in out.items() if n in SP._COMMON or n in there}

    def change(self, sp, choices) -> tuple:
        asked = [e[0] for e in map(entry, choices.get("on_roof") or ()) if e] if isinstance(choices.get("on_roof"), (list, tuple)) else None
        if asked is not None and SP._framed(sp) is self and "design" not in choices:
            choices = {**choices, "on_roof": self.settle({**sp, **choices}, sp).get("on_roof")}
        try:
            out, said = super().change(sp, choices)
        except ValueError as e:
            if SP._framed(sp) is self and any(str(e).endswith(f"has no choice '{n}'") and self.field(sp, n) is None for n in choices):
                raise ValueError("This bus does not have that choice") from None
            f = next((self.field(sp, n) for n in choices if str(e).endswith(f"has no choice '{n}'") or str(e).startswith(f"Bus: {getattr(self.field(sp, n), 'label', None)}: '") and str(e).endswith("is not known")), None) if SP._framed(sp) is self else None
            if f is None:
                raise
            raise ValueError(f"{f.label}: with the other choices made now this bus does not have that") from None
        if SP._framed(out) is not self:
            return out, said
        there = {f.id for f in self.fields(out)}
        if "access_ramp" in there and out.get("access_ramp") and out.get("open") != "all":
            if "open" in choices:
                out["access_ramp"] = 0
            else:
                out["open"] = "all"
        if SP._framed(sp) is self:
            said = [*said, *self._quiet(sp, out, choices, said)]
        if asked is None and SP._framed(sp) is self and isinstance(sp.get("on_roof"), (list, tuple)):
            asked = [e[0] for e in map(entry, sp["on_roof"]) if e]
        if asked is not None:                                         # what the drive needs there came along
            there_now = [entry(e)[0] for e in out.get("on_roof") or ()]
            said = [*said, *(f"{module('thing', i).label}: on the roof as well, this drive needs that" for i in part_of(out, "power").brings if i not in asked and i in there_now)]
        return {k: v for k, v in out.items() if k in there or k not in _every()}, said

    def title(self, sp) -> str:
        words = [bus_of(sp).label]
        for n in ("floor", "power", "doors"):
            f = self.field(sp, n)
            if f is not None and sp.get(n) not in (None, f.options[0].id):
                words += [small(o.label) for o in f.options if o.id == sp[n]]
        long = f"{self.layout(sp).size().length:.2f}"
        return ", ".join([*words, f"{long[:-1] if long.endswith('0') else long} m"])


@lru_cache(None)
def _every() -> frozenset:
    """Every choice any bus has: one that this one does not have is dropped; a word of a newer app is kept."""
    out = {"people", "curtains", "permit", "energy_at", "driven", "third", "length", "floor", "traffic", "doors", "door_1", "door_more", "door_2_at", "panes", "way_out", "pitch", "on_roof", "inside", "at_rear", "at_front", "at_side", "rim", "open", "sign", "sign_colour", "number", "bumper", "mirror_shell", *O.FACTS}
    from .bus_inside._full import MOVES
    out.update(key for key, label in MOVES.values())
    for role in ("front", "rear", "power", "seat", "door", "window", "mirror"):
        out |= {role, *(f"{role}_{f.id}" for m in modules(role) for f in m.fields)}
    return frozenset(out)


FRAME = BusFrame()


def _clear():
    for f in (_choices, _things, _fields, _every):
        f.cache_clear()
    FRAME.forget()


SHELF.changed.append(_clear)


# --------------------------------------------------------------------------------------------- how it drives (0846b, 0884b)
def for_drive(sp: dict, name: str = "") -> tuple:
    """(the front body as a ``drive_car.Wheeled``, the bodies behind it as ``drive_trailer.Trailer``s), none when it does not bend. The drive tool
    does the rest: ``drive_trailer.behind(model, track, trailers)`` = the way of each body, its angle at each joint."""
    from .. import drive_car as C, drive_trailer as T
    lay = FRAME.layout(sp)
    axles, bodies = lay.axle_list(), lay.bodies
    lock = math.radians(LOCK)

    def of(k, x0, steer):
        return tuple(C.Axle(round(a.x - x0, 4), 2 * a.y, lock if a.steered and steer else 0.0, a.driven, a.r, a.twin) for a in axles if lay.body_at(a.x) == k)
    size = lay.size()
    mine = of(0, 0.0, True)
    last = min(a.x for a in mine)
    rear = bodies[0].x1 if len(bodies) > 1 else size.rear
    if len(bodies) > 1:                                               # a bus that bends steers less far: no joint may reach its end on the tightest circle
        lock = min(lock, _lock(-last, max(a.y for a in axles if a.steered), [b.joint - last if k == 1 else b.joint - bodies[k - 1].joint for k, b in enumerate(bodies) if k], [min(a.x for a in axles if lay.body_at(a.x) == k) - b.joint for k, b in enumerate(bodies) if k]))
        mine = of(0, 0.0, True)
    hook = bodies[1].joint if len(bodies) > 1 else None
    model = C.Wheeled(C.Spec(name or bus_of(sp).label, C.Chassis(mine), size.front, last - rear, size.width, fifth=hook, **DRIVE), "truck")
    out = []
    for k, b in enumerate(bodies[1:], 1):
        x0 = b.joint
        ax = of(k, x0, False)
        more = k + 1 < len(bodies)
        end = b.x1 if more else size.rear
        out.append(T.Trailer(f"{name or bus_of(sp).label}, {('rear', 'last')[k - 1]} body", "semi", ax, round(b.x0 - x0, 4), round(min(a.x for a in ax) + x0 - end, 4), size.width, fold=math.radians(BEND),
                             fifth=round(bodies[k + 1].joint - x0, 4) if more else None))
    return model, tuple(out)


def _lock(base: float, y: float, behind, ahead) -> float:
    """How far the front wheels may turn (radians) so that each joint stays 4 degrees off its end going round for ever: ``behind`` = the joint
    after the axle before it (negative), ``ahead`` = the next axle after that joint (negative)."""
    r = y + .5
    while r < 40.0:
        q, worst = r, 0.0
        for h, d in zip(behind, ahead):
            far = math.hypot(q, h)
            if far <= -d + .05:
                worst = 180.0
                break
            worst = max(worst, math.degrees(math.atan2(abs(h), q) + math.asin(-d / far)))
            q = math.sqrt(far * far - d * d)
        if worst <= BEND - 4.0:
            break
        r += .05
    return math.atan2(base, r - y)


LOCK = 53.0                             # degrees the inner front wheel turns (eCitaro's sheet: REF-buses.md, part 1)
BEND = 54.0                             # degrees a joint bends at most (Citaro G; part 3)
BACKWARDS = 45.0                        # … reversing (an estimate: use 45 – 50; part 3)
DRIVE = dict(top=80.0 / 3.6, back=2.2, acc=1.0, dec=2.5, a_lat=1.5, lock_time=2.5, ratio=20.0, tol=0.10, power=9.0)      # our own choice
