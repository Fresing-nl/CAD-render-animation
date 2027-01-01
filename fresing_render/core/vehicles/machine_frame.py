"""What the modules of a machine say (task 0891a; no Blender). How to write one: ``tasks/0891/MACHINE-API.md``.

A **machine type** (a forklift, a digger) is a file in ``machine_kinds/``: its size classes, which modules it can have and its ``plan`` = where
things go. The modules – bodies, counterweights, drives, wheels, drivers' places, arms, legs, small things, shapes – are files in
``machine_parts/``, what hangs in front in ``machine_tools/``. All are found by name; no module knows another. ``machine_space.py`` puts them
together and says in a sentence what does not fit; ``machine_arm.py`` works out what moves.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Optional

from . import kit, spec as SP
from .machine_arm import MEASURED, Move, Rig
from .modular import Frame, Module, Shelf, joined
from .spec import Design, Field, Kind, Number, Option, Several

GROUPS = ("Machine", "Drive and wheels", "Driver", "Arm", "In front", "Also on it", "Legs", "Things", "How it stands", "Condition")
ROLES = {  # what a machine is made of: role -> (name of the choice, its group), in the order of the page
    "body": ("Body", "Machine"), "weight": ("Counterweight", "Machine"), "drive": ("Drive", "Drive and wheels"), "run": ("Wheels", "Drive and wheels"),
    "place": ("Driver's place", "Driver"), "arm": ("Arm", "Arm"), "coupler": ("Quick coupler", "In front"), "tilt": ("Tilts and turns the tool", "In front"),
    "under": ("Coupler under that", "In front"), "tool": ("In front", "In front"), "thumb": ("Thumb", "In front"), "legs": ("Legs", "Legs")}
CHAIN = ("coupler", "tilt", "under")    # what may sit between the arm's head and the tool, in this order (task 0908a)
TYRES = (("air", "Air", 5), ("solid", "Solid rubber", 5), ("foam", "Filled with foam", 1), ("poly", "Polyurethane", 5))
STEERS = {"rear": "Rear wheels", "front": "Front wheels", "all": "All wheels", "bent": "Bent in the middle", "skid": "One side faster than the other", "each": "Every wheel by itself", "crab": "All wheels alike, also sideways"}
ROLES["extra"] = ("Also on it", "Also on it")      # a second thing that moves, beside the arm: a ripper behind a bulldozer, a hood that opens (0891g)
STANDS = (("drive", "As it drives", 4), ("half", "Half up", 0), ("up", "Up", 0), ("out", "Up and out", 0))

# triangles: close, near, light (tasks/0885-simple-and-detailed-vehicles.md: the whole machine at most 200,000, 60,000, 6,000)
BUDGET = {"body": (60000, 16000, 850), "weight": (20000, 4500, 350), "drive": (12000, 2200, 150), "cab": (40000, 14000, 900), "wheel": (8000, 1500, 110), "tyre": (8000, 1500, 90),
          "axle": (6000, 700, 50), "arm": (10000, 1500, 280), "ram": (1420, 330, 36), "line": (2600, 420, 40), "tool": (26000, 4500, 420), "leg": (7000, 900, 100), "thing": (6000, 700, 60)}
FAR = {"body": 50, "cab": 50, "wheel": 22, "weight": 14, "drive": 0, "tyre": 0, "axle": 0, "arm": 48, "ram": 0, "line": 0, "tool": 14, "leg": 24, "thing": 0}


# --------------------------------------------------------------------------------------------- where things go
@dataclass(frozen=True)
class Mount:
    """An edge to put small things on: its middle, which way is out, half its length across; ``on`` = "" (with what carries it) or a node."""
    at: tuple
    look: tuple = (0.0, 0.0, 1.0)
    half: float = .4


@dataclass(frozen=True)
class Plan:
    """The places of one machine, all joints at zero (metres; front axle x = 0, road z = 0)."""
    rear: float                         # its counterweight's back, with the usual one
    nose: float                         # the chassis' front end, without what is hung on
    under: float                        # clear of the ground
    floor: float                        # where the driver's feet are
    deck: float                         # the chassis' or hood's upper side
    seat: tuple = (0.0, 0.0)            # the middle of the driver's place, x and y
    room: tuple = (1.3, 1.0)            # … its length and width
    arm: tuple = (0.0, 0.0, 0.0)        # where the arm is hung on: a mast's foot, a boom's pin
    arm_wide: float = .8                # how wide it may be there
    face: float = 0.0                   # where the front face of what it carries should be, as it drives
    ring: tuple = ()                    # (x, y, z): the upper part turns about it
    waist: float = 0.0                  # x of the hinge of a machine that bends
    legs: tuple = ()                    # free stretches for legs: ((x from, x to), …), the front one first
    leg_z: float = .6
    mounts: dict = field(default_factory=dict)      # roof_front, roof_rear, hood, rear, side, post, … -> Mount; the driver's place brings the roof's
    exhaust: tuple = ()                 # where an exhaust comes out: (x, y, z), a fourth number: its end turns to that side; () = beside the hood's rear
    bottle: tuple = ()                  # where a gas bottle lies: the middle of its cradle's foot
    flap: tuple = ()                    # the engine's or battery's cover on the side: (x from, x to, y, z from, z to)
    tool_wide: float = 0.0              # how wide what hangs in front may be, 0 = as wide as the machine
    carriage: float = 0.0               # how wide the carriage is that forks hang on, 0 = as wide as what hangs in front may be
    look: str = ""                      # the finished look these places are for ("forklift_35"): the modules that have it draw it, the others are as ever
    angle: dict = field(default_factory=dict)       # {steer: degrees}: how far this one steers, where that is less than its wheels can
    link: Optional[Callable] = None     # link(ahead, y, r, w) -> steering.Link: the cylinder, rods and arms that turn the wheels of an axle (ahead: +1 the front one, -1 a rear one); None = the axle draws its own; a link whose cylinder has no radius: it lies out of sight, only the nodes beside the wheels (knuckle_fl …)
    solids: tuple = ()                  # what a tool may not go into: ((x0, x1, half width – or (half width, ) = outside it: legs –, z0, z1, turns with the upper part), …)
    axle_roll: float = 0.0              # free travel either side of level on the rear trunnions, degrees


# --------------------------------------------------------------------------------------------- what a module says
@dataclass(frozen=True)
class Klass:
    """A size class. ``n`` = its numbers for the plan and the modules: wheelbase, width, top, tyres …"""
    id: str
    label: str
    lifts: float                        # tonnes: a class, not a load chart
    n: dict = field(default_factory=dict)
    often: float = 1.0


@dataclass(frozen=True)
class Machine(Module):
    """A type of machine = a design of the kind ``kind``. ``has`` = {role: the modules it can have, the first is what a new one has}."""
    kind: tuple = ("forklift", "Forklift")
    sizes: tuple = ()
    has: dict = field(default_factory=dict)
    steers: tuple = ("rear",)
    tyres: tuple = ("air", "solid", "foam")
    plan: Callable = None               # plan(g) -> Plan; g = the size class's numbers + lifts, wheelbase, width, top, run, steer, tyre_r …
    usual: dict = field(default_factory=dict)       # {"things": ("beacon",), …}
    starts: dict = field(default_factory=dict)      # {id: (name, {choices})}: well-known ones to begin with
    drives: dict = field(default_factory=dict)      # {move: how it is while it drives}, where the arm's own way does not go (its tool would sit in the feet)
    offered: bool = False
    colour: str = "RAL 1003"
    about: str = ""
    often: float = 1.0
    role = "machine"

    def size(self, i) -> Klass:
        return next((k for k in self.sizes if k.id == i), self.sizes[0])


@dataclass(frozen=True)
class Body(Module):
    """The chassis with its hood. ``make`` = what stands with the arm; ``base`` = a shape (role "shape") of its own: under a part that turns
    the lower half, on a machine that bends the front half."""
    base: str = ""
    role = "body"


@dataclass(frozen=True)
class Weight(Module):
    """A counterweight. ``back`` = metres it is longer than the usual one, ``holds`` = how much more it holds in balance."""
    back: Callable = lambda v: 0.0
    holds: float = 1.0
    role = "weight"


@dataclass(frozen=True)
class Drive(Module):
    """What drives it, and what one sees of that: a bottle, a battery's door, an exhaust."""
    role = "drive"


@dataclass(frozen=True)
class Wheel:
    """One wheel: its middle, on the left (``side`` 1) or the right. ``twin`` = another one inside it, that many metres."""
    node: str
    at: tuple
    side: int
    r: float
    w: float
    steered: bool = False
    driven: bool = False
    twin: float = 0.0


@dataclass(frozen=True)
class Run(Module):
    """What it goes on. ``wheels(v)`` -> [(x, half track, front tyre?, steered, driven, twin?), …], one per axle; tracks: () and ``make``."""
    wheels: Callable = lambda v: ()
    tracks: bool = False
    steers: tuple = ("rear", "front", "all", "bent", "crab")
    angle: dict = field(default_factory=lambda: {"rear": 75.0, "front": 38.0, "all": 36.0, "bent": 40.0, "crab": 32.0})
    most: float = 1e9                   # tonnes of the size class it is made for
    pair: bool = False                  # the last axle's two wheels turn together about their middle
    wheel: str = "wheel"                # the shape of its wheels, of the second one beside a twin (a row with y = 0: one wheel in the middle)
    second: str = "tyre"
    beam: bool = True                   # False: no axle to be seen, the wheels sit in legs or under a cover that the body draws
    hubs: bool = True                   # False: the kind draws itself what a steered wheel turns on
    shapes: dict = field(default_factory=dict)      # {"wheel": the id of its own shape for it, "axle": …, "tyre": …} (0891f)
    moves: tuple = ()                   # numbers of its own: front wheels that lean, a drum set off sideways (0891g)
    more: Optional[Callable] = None     # more(v, rig) -> the wheels' ``Rig`` with what these numbers move put in (0891g)
    fits: Callable = lambda v: ()       # as ``Tool.fits`` (0891f)
    role = "run"


@dataclass(frozen=True)
class Place(Module):
    """The driver's place. ``mounts(v)`` -> {name: Mount}; ``roof`` = it is as high as ``v.top``; ``high(v)`` = how high it is otherwise."""
    mounts: Callable = lambda v: {}
    roof: bool = True
    high: Callable = lambda v: v.deck
    marks: Callable = lambda v: ()      # places it reaches out to further than the machine, as ``Rig.marks`` but on what carries it (0891f)
    role = "place"


@dataclass(frozen=True)
class Arm(Module):
    """What moves the tool. ``work(v)`` -> ({its own numbers that were automatic}, [(what does not fit, in a sentence; the choices it is about), …]);
    ``rig(v, base)`` -> ``machine_arm.Rig`` standing on the node ``base``; ``moves`` = its numbers with the widest range of any size. ``head`` = how a
    tool is hung on: ``HEADS``. ``high(v)`` = how high it is, lowered (a door)."""
    work: Callable = lambda v: ({}, [])
    rig: Callable = None
    moves: tuple = ()
    head: str = "carriage"
    high: Callable = lambda v: 0.0
    wide: float = 0.0                   # metres it needs between the wheels, or beside the cab
    stands: dict = field(default_factory=dict)      # {"half": {move: share of its way up}, …} when it is not simply all of them
    tools: Callable = lambda v: 1.0     # how big a tool it carries, against the usual one of this machine (a long arm: a small one)
    poses: Callable = lambda v, pose: ()    # as ``Legs.poses``: numbers that depend on each other (nothing goes up before the legs are down)
    digs: bool = False                  # its end may go below the ground: a blade, a trencher's boom (0891g)
    role = "arm"


@dataclass(frozen=True)
class Coupler(Module):
    """Between the arm and the tool. Drawn from the arm's head; the tool then hangs ``ahead`` metres further out. One with parts that move has a
    ``rig(v, base, at)`` as a tool has, whose ``head`` = (node, point) is where the next one hangs; its ``make`` is then not used."""
    ahead: Callable = lambda v: 0.0
    heads: tuple = ("coupler", "pins")
    rig: Optional[Callable] = None
    moves: tuple = ()
    fits: Callable = lambda v: ()       # as ``Tool.fits``
    role = "coupler"


@dataclass(frozen=True)
class TiltHead(Coupler):
    """What tilts and turns the tool under the arm or its coupler (task 0908a)."""
    role = "tilt"


@dataclass(frozen=True)
class Under(Coupler):
    """What holds the tool under a ``TiltHead``: a coupler, or one with a gripper."""
    role = "under"


@dataclass(frozen=True)
class Thumb(Module):
    """A finger on the stick that holds against the bucket. ``rig(v, end)``: ``end`` = the tool's pin, on the node "stick"."""
    rig: Callable = None
    moves: tuple = ()
    fits: Callable = lambda v: ()
    role = "thumb"


@dataclass(frozen=True)
class Tool(Module):
    """What hangs in front, drawn from the arm's head (``HEADS`` says where that is). ``box(v)`` = ((x, y, z) least, (x, y, z) most)."""
    heads: tuple = ("carriage",)
    box: Callable = lambda v: ((0.0, -.5, 0.0), (1.0, .5, .5))
    takes: tuple = (0.0, 1e9)           # the size classes (tonnes) it is made for
    ahead: Callable = lambda v: 0.0     # metres it pushes the load forward
    least: Callable = lambda v: 0.0     # tonnes that must be left to carry for it to make sense
    digs: bool = False                  # it may go below the ground
    carried: str = ""                   # "level" = as it drives it is held level, "ground" = level and down on the ground (a broom); "" = as the arm rests
    fits: Callable = lambda v: ()       # [(why its own numbers do not suit this machine, the choices it is about), …], as ``Arm.work``
    moves: tuple = ()
    rig: Optional[Callable] = None      # rig(v, base, at) -> Rig of its own moving parts, standing on ``base`` at the point ``at``; its ``make`` is then not used
    tip: Optional[Callable] = None      # tip(v) -> the point it works with (a bucket: the middle of its edge); None = the middle of its box's far side
    tip_on: str = ""                    # the node of its own that point sits on; "" = the one the tool hangs on
    starts: tuple = ()                  # ((a move of the arm, its number), …): how the arm stands with it when nobody says (a drill's mast stands up beyond the stick, task 0908e)
    points: tuple = (1.0, 0.0, 0.0)     # the way it works, in the same frame: a hammer along the stick, a bucket's teeth down
    role = "tool"


@dataclass(frozen=True)
class Legs(Module):
    """Legs or outriggers. ``room(v)`` = metres along the machine each takes, ``pairs`` = how many of ``Plan.legs`` it uses; ``rig(v, base)``.
    Legs that carry the machine (task 0908a) say with ``feet(v)`` what of them stands on the ground, ``axles(v)`` = the wheels on them."""
    room: Callable = lambda v: .3
    pairs: int = 1
    rig: Callable = None
    fits: Callable = lambda v: ()       # as ``Tool.fits``
    moves: tuple = ()
    feet: Optional[Callable] = None     # feet(v) -> [``machine_stand.Leg``, …]
    axles: Callable = lambda v: ()      # -> [kit.Axle, …]
    poses: Callable = lambda v, pose: ()    # what of a pose does not go: [(a sentence, the choices it is about), …]
    raises: Optional[Callable] = None   # raises(v) -> (metres, height(pose) -> 0 … 1): legs that lift the machine off its wheels; all of it then rides on the node "raised"
    role = "legs"


@dataclass(frozen=True)
class Extra(Module):
    """A second thing that moves, not the arm: a ripper, a hood that opens (0891g). ``rig(v, base)`` stands on the node ``base`` the arm stands on – or on one the
    wheels brought (``Run.more``)."""
    rig: Callable = None
    moves: tuple = ()
    fits: Callable = lambda v: ()       # as ``Tool.fits``
    role = "extra"


@dataclass(frozen=True)
class Thing(Module):
    """A small thing on an edge. ``mount`` = the names of the edges it can sit on, best first; ``wide(v)`` = metres it takes along it; ``at`` = where on it
    it would like to be: -1 the right end … 1 the left; ``both`` = one at each end. ``at`` may be a function of ``v``."""
    mount: tuple = ("roof_rear",)
    wide: Callable = lambda v: .2
    at: object = 0.0
    both: bool = False
    high: Callable = lambda v: 0.0      # above the edge
    role = "thing"


@dataclass(frozen=True)
class Shape(Module):
    """A shape an arm, a leg or the wheels are made of, named in ``Put.shape``. Its ``fields`` stay empty: it is drawn from what ``Put.v`` says."""
    role = "shape"


HEADS = {  # where a tool's x = y = z = 0 is, and what holds it
    "carriage": "a mast's carriage: x = the forks' front face, z = the forks' underside",
    "coupler": "a boom's or loader's quick coupler: x = the forks' front face, z = the forks' underside; a bucket's back edge",
    "pins": "a digger's stick: the pin at its end; x points on along the stick, z away from the driver's side when the stick hangs",
    "hook": "a rope: the point the hook hangs from; z up",
    "deck": "a platform: its floor's middle"}

# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    "lifts": "tonnes, the size class", "klass": "the size class", "wheelbase": "metres between the first and the last axle", "width": "the machine's width", "top": "the roof's height above the road",
    "door": "the height of the door it must go through, None = any", "rear": "x of the back", "nose": "x of the chassis' front end", "under": "clear of the ground", "floor": "height of the driver's floor",
    "deck": "height of the hood or chassis", "seat": "x, y of the driver's place", "room": "its length and width", "arm": "x, y, z where the arm is hung on", "arm_wide": "how wide it may be there",
    "face": "x of the front face of what it carries, as it drives", "ring": "x, y, z of the ring it turns on, () = none", "waist": "x where it bends", "legs": "free stretches for legs", "leg_z": "the height of their beams",
    "tyre_r": "the (front) tyre's radius", "tyre_w": "its width", "rear_r": "the rear tyre's radius", "rear_w": "its width", "tyre": "air, solid or foam", "run": "the wheels' module", "steer": "which wheels steer",
    "swing": "degrees the steered wheels turn at most, the inner one", "clear": "half the width that stays free between the wheels, turned too",
    "drive": "the drive's module", "place": "the driver's place's module", "weight": "the counterweight's module", "tool": "the tool's module", "tilt": "what tilts the tool", "doors": "closed or open", "n": "the size class's other numbers, as ((name, number), …)",
    "exhaust": "x, y, z where an exhaust comes out, optional fourth number for the outlet side", "carriage": "how wide the carriage is that forks hang on, 0 = as wide as a tool may be", "bottle": "x, y, z of a gas bottle's cradle", "flap": "x from, x to, y, z from, z to of the engine's or battery's cover",
    "look": "the finished look the places are for, '' = none", "half": "a small thing: half the length of the edge it sits on",
    # shapes: what ``Put.v`` may say
    "long": "a shape's length", "high": "its height", "wide": "its width", "thick": "its wall", "r": "its radius", "bore": "a tube's inner radius", "foot": "a cylinder's barrel: it has the lower eye",
    "eye": "a rod's eye", "points": "a hose's or chain's way", "part": "which of several", "drop": "how far it reaches down", "bend": "how far it is bent", "count": "how many", "steered": "is the axle steered",
    "driven": "is it driven", "track": "metres between the middle and the wheel", "side": "1 left, -1 right", "sizes": "more numbers, in the order the shape says",
    "fork": "how wide the fork at its end is", "scale": "1 = drawn for a 22 t digger", "back": "how far along something sits", "up": "how far above", "ahead": "how far before", "tall": "half the height of a steered hub's housing", "root": "how far out it goes to the wheel's disc", "over": "how far outside", "end": "half the length of a rod", "lever": "the length of an arm on it"}

SHELF = Shelf(("machine_parts", "machine_tools", "machine_kinds"), FACTS)
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


def machine_of(sp: dict) -> Machine:
    return module("machine", sp["design"][len("machine_"):])


def designs() -> list:
    """The machine types as designs. A kind that is not there yet is registered with them."""
    out = []
    for m in sorted(modules("machine"), key=lambda m: m.id):
        if SP.get(m.kind[0]) is None:
            SP.register(Kind(*m.kind, "machine", (), weight=.3, plates=False))
        out.append(Design("machine_" + m.id, m.label, m.kind[0], lambda sp: FRAME.layout(sp).size(), make, version=m.version, weight=m.often, offered=m.offered, colour=m.colour, about=m.about,
                          waist=lambda sp: FRAME.layout(sp).waist(), fields=(), frame=FRAME, pose=lambda sp: FRAME.layout(sp).shares()))
    return out


# --------------------------------------------------------------------------------------------- the choices of a machine
def _range(m: Machine, name: str, less=.88, more=1.12) -> tuple:
    vals = [k.n[name] for k in m.sizes]
    return round(min(vals) * less, 2), round(max(vals) * more, 2)


@lru_cache(None)
def _fixed(machine_id: str) -> tuple:
    m = module("machine", machine_id)

    def one(i, label, options, group):
        opts = [Option(*o) for o in options]
        lead = m.usual.get(i)
        return Field(i, label, tuple(sorted(opts, key=lambda o: o.id != lead)), True, group)
    head = [one("size", "Size", [(k.id, k.label, k.often) for k in m.sizes], "Machine"),
            *(Number(i, label, *_range(m, i), .01, "m", True, "Machine") for i, label in (("wheelbase", "Wheelbase"), ("width", "Width"), ("top", "Height of the roof"))),
            Number("door", "Goes through a door (arm lowered) of", 1.8, 5.0, .05, "m", True, "Machine")]
    things = [t for t in modules("thing")]
    last = [Several("things", "Lamps and small things", tuple(Option(t.id, t.label, t.weight, t.fields) for t in things), True, "Things"),
            Field("doors", "Doors", (Option("closed", "Closed", 1), Option("open", "Driver's door open", 0)), True, "Condition")]
    return tuple(head), tuple(last)


@lru_cache(None)
def _role(machine_id: str, role: str) -> tuple:
    """The choice of a module, () when this machine never has one."""
    m = module("machine", machine_id)
    got = [module(role, i) for i in m.has.get(role, ()) if i]
    if not [g for g in got if g is not None]:
        return ()
    opts = [Option("none", "None", 1)] if "" in m.has[role] else []
    opts += [Option(g.id, g.label, g.weight) for g in got if g is not None]
    first = m.has[role][0] or "none"
    return (Field(role, ROLES[role][0], tuple(sorted(opts, key=lambda o: o.id != first)), True, ROLES[role][1]),)


@lru_cache(None)
def _own(role: str, i: str) -> tuple:
    return tuple(replace(f, id=f"{role}_{f.id}", group=ROLES[role][1]) for f in module(role, i).fields)


@lru_cache(None)
def _pose(ids: tuple) -> tuple:
    """The numbers of the pose: every move of the modules it has."""
    out, seen = [], set()
    for role, i in ids:
        for q in getattr(module(role, i), "moves", ()):
            if q.id not in seen:
                seen.add(q.id)
                out.append(Number("to_" + q.id, q.label, q.lo, q.hi, q.step, q.unit, True, "How it stands", True))
    return tuple(out)


def part_of(sp: dict, role: str) -> Optional[Module]:
    """The module chosen for a role; its machine's usual one when the word is not known; None = it has none."""
    m = machine_of(sp)
    ids = m.has.get(role, ())
    i = sp.get(role)
    if i == "none" and "" in ids:
        return None
    if i in ids and i:
        return module(role, i)
    return module(role, ids[0]) if ids and ids[0] else None


SLEW = Move("slew", "Upper part turned", -180.0, 180.0, "°", 1.0)
STEER = Move("steer", "Wheels turned", -180.0, 180.0, "°", 1.0)


def fields(sp: dict) -> tuple:
    m = machine_of(sp)
    head, last = _fixed(m.id)
    out, ids = list(head), []
    for role in ROLES:
        out += _role(m.id, role)
        got = part_of(sp, role)
        if got is not None:
            if got.id not in ("loader", "dozer", "loader_cab", "dozer_cab") or role not in ("body", "place") or FRAME.full_for(sp):
                out += _own(role, got.id)
            ids.append((role, got.id))
        if role == "run" and got is not None and not got.tracks:
            out.append(Field("tyre", "Tyres", tuple(Option(*t) for t in TYRES if t[0] in m.tyres), True, "Drive and wheels"))
            ways = [s for s in m.steers if s in got.steers]
            out.append(Field("steer", "Steers with", tuple(Option(s, STEERS[s], 1) for s in ways or m.steers), True, "Drive and wheels"))
    out.append(Field("stand", "Stands", tuple(Option(*s) for s in STANDS), True, "How it stands"))
    out += _pose(tuple(ids))
    run = part_of(sp, "run")
    if run is not None and not run.tracks and m.steers not in (("skid",), ("each",)) and (sp.get("steer") or "") != "skid":
        out.append(_number(STEER))
    if "turns" in m.gives:
        out.append(_number(SLEW))
    return (*out, *last)


def _number(q: Move) -> Number:
    return Number("to_" + q.id, q.label, q.lo, q.hi, q.step, q.unit, True, "How it stands", True)


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole machine as one model."""
    lay = FRAME.drawn(sp, split)
    out = joined(lay.pieces(), lay.axle_list(), level, split, BUDGET)
    if split:
        out.doors = {**lay.hinges(), **out.doors}
    return out


def _whole(sp: dict) -> dict:
    """Without the numbers of a movement this machine does not have (the usual arm had it, the chosen one does not)."""
    ids = {f.id for f in fields(sp)}
    return {k: v for k, v in sp.items() if not (k.startswith("to_") and k not in ids)}


def starts(machine_id: str = "") -> dict:
    """{id: (name, the whole text)}: the machines to begin with."""
    return {i: (label, _whole(SP.new(m.kind[0], design="machine_" + m.id, **c))) for m in modules("machine") if machine_id in ("", m.id) for i, (label, c) in m.starts.items()}


class MachineFrame(Frame):
    @staticmethod
    def full_for(sp):
        m = machine_of(sp)
        if m.id not in ("wheel_loader", "bulldozer"):
            return False
        size = sp.get("size") or m.usual.get("size")
        pair = (m.id, size, part_of(sp, "body").id)
        return pair in (("wheel_loader", "20", "loader"), ("bulldozer", "19", "dozer")) and part_of(sp, "drive").id == "diesel"


    shelf = SHELF
    limits = (BUDGET, FAR)
    order = ("things", "doors", "stand", "tyre", "top", "wheelbase", "width", "weight", "coupler", "steer", "drive", "place", "legs", "run", "door", "body", "extra", "thumb", "under", "tilt", "tool", "arm", "size")
    size_fields = ()
    lead = ("size", "run", "arm", "tool")
    prefixes = tuple(ROLES)

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        from .machine_space import Layout
        return Layout(sp)

    def drawn(self, sp, split=False):
        return _Parts(self.layout(sp)) if split else self.layout(sp)

    def unlike(self, sp, name, a, b) -> float:
        if name == "size":
            m = machine_of(sp)
            return abs(m.size(a).lifts - m.size(b).lifts)
        return 9.0 if b == "none" else 0.0

    def title(self, sp) -> str:
        m, lay = machine_of(sp), self.layout(sp)
        words = [p.label for r in ("drive", "place", "tool") if (p := lay.has.get(r)) is not None]
        high = [f"to {lay.value('arm_height'):g} m"] if "arm_height" in lay.f and lay.value("arm_height") else []
        return ", ".join([m.label, lay.klass.label.split(",")[0], *high, *(w[:1].lower() + w[1:] for w in words)])

    def mechanism(self, sp) -> dict:
        """What moves, as plain data: ``machine_space.Layout.mechanism``."""
        return self.layout(sp).mechanism()

    def towards(self, sp, target, **kw) -> tuple:
        """The machine with its tool at a place (x, y, z; None = any): (its text, metres it is still off)."""
        lay = self.layout(sp)
        pose, off = lay.rig.towards(target, lay.pose, **kw)
        return {**sp, **{"to_" + k: round(v, 3) for k, v in pose.items() if self.field(sp, "to_" + k) is not None}}, off


class _Parts:
    """A layout as it is drawn in parts: every joint at zero, the joints bring the parts to where they are."""
    def __init__(self, lay):
        self.lay = lay

    def __getattr__(self, name):
        return getattr(self.lay, name)

    def pieces(self):
        return self.lay.pieces(True)


FRAME = MachineFrame()


def _clear():
    for f in (_fixed, _role, _own, _pose):
        f.cache_clear()
    MEASURED.clear()
    FRAME.forget()


SHELF.changed.append(_clear)
