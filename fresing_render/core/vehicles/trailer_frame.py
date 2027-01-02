"""What the modules of a trailer say (task 0884a; no Blender). How to write one: ``tasks/0884/TRAILER-API.md``.

A coupling, a front, a frame, an axle, legs, a body, a load, a thing on it, rear lamps: one file (or a few in one file) in ``trailer_chassis/``,
``trailer_extras/``, ``trailer_bodies/`` or ``trailer_loads/``, found by its name. No module knows another. ``trailer_space.py`` hands out the places
and says in a sentence what does not fit; ``modular.py`` = what holds for every vehicle put together.

**Places along a trailer are counted from what it couples by, to the rear** (``d``, metres; what stands ahead of a king pin is negative). The
vehicle's own x is 0 at its first axle: ``x = first - d``.

A **start** (``start(...)`` in ``designs/<id>.py``) is a design: a set of choices to begin with. Every choice can be changed afterwards.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Callable, Optional

from . import kit, loads
from .modular import Frame, Module, Shelf, joined
from .spec import Design, Field, Number, Option, Several, entry

GROUPS = ("Kind", "Length and bed", "Axles and steering", "Front", "Things", "Load", "Condition")      # in the page's order (task 0884m)

# triangles: close, near, light. The whole trailer: 200,000, 60,000, 6,000 (tasks/0885-simple-and-detailed-vehicles.md). "wheels" = a wheel of a
# trailer with more than four lines
BUDGET = {"wheel": (9000, 2600, 130), "wheels": (5600, 1500, 70), "axle": (6000, 1300, 60), "axles": (3000, 700, 50), "frame": (40000, 12000, 1300), "front": (16000, 4200, 400),
          "coupling": (8000, 1800, 180), "legs": (12000, 2600, 200), "body": (90000, 24000, 2300), "load": (50000, 13000, 1500), "thing": (12000, 2600, 190), "edge": (900, 330, 50),
          "lamps": (14000, 4200, 520), "shape": (4000, 1100, 180), "lashing": (30000, 9000, 700)}
REAR_DOORS = {"door_rl": "Rear door, left", "door_rr": "Rear door, right"}         # ``moving`` of a body with two rear doors
FAR = {"wheel": 22, "wheels": 12, "axle": 0, "axles": 0, "frame": 60, "front": 30, "coupling": 0, "legs": 12, "body": 90, "load": 60, "thing": 12, "edge": 0, "lamps": 12, "shape": 0, "lashing": 0}


# --------------------------------------------------------------------------------------------- what a module says
@dataclass(frozen=True)
class Deck:
    """A level stretch something can stand on: from ``d0`` to ``d1``, its top at ``z``."""
    d0: float
    d1: float
    z: float
    name: str = "floor"                 # "floor" = the main one; "neck", "bed" (low, between the wheels), "bogie" (over the wheels), "front"

    @property
    def length(self) -> float:
        return self.d1 - self.d0


@dataclass
class Lay:
    """How a frame lies: what ``Chassis.lay(q)`` gives back."""
    decks: tuple                        # Deck, front to rear
    rear: float                         # the rear edge
    axles: tuple                        # every line, front to rear
    under: tuple                        # ((d0, d1), …): where things can hang beside and under the frame (the wheels are taken out afterwards)
    split: tuple = ()                   # where it is pulled apart: what lies behind moves with the rear part
    spots: tuple = ()                   # where a 20 ft container may stand (its front), the rearmost first; () = at the rear only
    seat: tuple = ()                    # (d0, d1): what a load that is locked or held at its ends rests on (container locks, bolsters)
    laid: tuple = ()                    # numbers of the frame's own that its ``lay`` worked out and its drawing asks for (``v.laid``); a load on a shaft: how high that is, first


@dataclass(frozen=True)
class Coupling(Module):
    """What it is pulled by. x = 0 the king pin or the eye, z = 0 the road."""
    how: str = "fifth_wheel"            # fifth_wheel | drawbar | ball
    height: tuple = (1.0, 1.35, 1.15)   # above the road: least, most, usual
    ahead: tuple = (.5, 2.5, 1.60)      # a king pin: metres of trailer ahead of it; an eye: from it to the bed's front edge. Least, most, usual
    turns: bool = False                 # the front axles turn with the drawbar
    fold: float = 90.0                  # degrees to what pulls it
    wide: tuple = (2.40, 3.0)           # metres: the narrowest and the widest trailer with it
    role = "coupling"


@dataclass(frozen=True)
class Front(Module):
    """From the coupling to where the frame begins. x = 0 the king pin, z = 0 the road."""
    length: Optional[tuple] = None      # (least, most, step, usual) from the king pin to its end (the choice "neck"); None = it is part of the frame
    deck: Optional[tuple] = None        # (least, most, usual): it has a deck of its own at that height (the choice "neck_z")
    clear: Callable = lambda q: 9.0     # metres behind the king pin that stay free for the truck's rear end, below the coupling's height
    high: Callable = lambda q: 0.0      # its highest point above the road
    out: float = 0.0                    # how far it stands out before its front edge
    couples: tuple = ("king_pin",)      # the couplings it goes with
    stands: tuple = ("square", "wheel")         # the legs that have room under it; () = any
    floor_over: float = 0.0             # it needs the bed this far above the coupling: what is automatic is at least that high (0: it does not matter)
    legs_to: float = 0.0                # the legs stand at least this far before its end (0: it does not matter)
    role = "front"


@dataclass(frozen=True)
class Chassis(Module):
    """The frame from its front to the rear. x = 0 the king pin or the eye, z = 0 the road. ``numbers`` = {choice: (least, most, step, usual)} for what
    can be sized: ``length`` (front edge to rear edge, pushed together) or – when the length follows from the axles – ``bed`` (the low bed); ``floor``."""
    lay: Callable = None                # lay(q) -> Lay; q = the layout with the numbers worked out (trailer_space.Layout)
    numbers: dict = field(default_factory=dict)
    fronts: tuple = ("straight", "level")       # the fronts, kinds of axle, tyres it goes with; the first = what it gets
    axle: tuple = ("beam",)
    tyres: tuple = ()                   # () = every one
    lines: tuple = (1, 6)               # the least and most lines of axles
    front_lines: tuple = (0, 0)         # … and of lines before the bed
    over: float = .20                   # metres from the top of a tyre to the bed over it
    pull: Optional[tuple] = None        # (metres of the first pull, of each further one, step): how far it pulls out; how many: its own choice "tubes" ("1", "2", … "9")
    over_pin: float = .10               # metres from the coupling's height to the bed, at least
    couplings: Callable = lambda q: {}  # {"fifth_wheel": (x, z)}: what can be coupled to the frame itself; x from the rear edge, z above the road
    widens: float = 0.0                 # metres it can be made wider on both sides together
    legs: Callable = lambda q: q.floor - .21        # where the legs hang: their upper end
    pulls: Callable = lambda q: 0.0     # how far it is pulled out when nobody says so (as far as its load is longer)
    well: float = 0.0                   # an open well between its wheels: how wide a load in it can be
    girder: float = .60                 # its beams: metres from the middle
    under: Callable = lambda q: .80     # their lower edge above the road, between legs and wheels
    low: Callable = None                # low(v, d): the beams' lower edge over an axle at d (v = the frame's own values): the axle hangs there
    nose: Callable = lambda q: {}       # the lamps and hose heads at the front: head_z, lamp_z, lamp_y, bar (a beam for them), lamps_at (d, when not at the front), out
    marks: Callable = None              # marks(q, d) -> (height, where its arm begins or None) of a side marker at d; None = on the edge of the bed
    usual: dict = field(default_factory=dict)       # what it brings when it is chosen: {"body": "open", "stand": "ram", "permit": "yes", "overhang": 1.4 …}
    flat: float = 0.0                   # its top, when it is not a number to choose
    out: float = 0.0                    # the lamp bar stands this far behind its rear edge
    top: Callable = lambda q: 0.0       # its highest point above the road where that is not a deck
    trough: Callable = lambda q: ()     # a well in its bed for steel coils: (from, to) behind the bed's front edge, how deep
    follows: Optional[Callable] = None  # follows(q) -> {number: value}: what is automatic by the load it holds ("pull" by a blade's length); ``q.held`` = the load
    tare: Optional[Callable] = None     # tare(q, lines) -> tonnes empty, without the body, where the usual rule by length does not hold (nothing between two dollies)
    pack: Callable = lambda q: 0.0      # how high the timbers under a load are, where its wheels stand up through the bed
    slow: float = 1.0                   # driven only slowly (10 to 25 km/h): its tyres carry that many times what they do on a motorway
    rows: Callable = lambda q: (0.0,)   # modules side by side: the middle of each, the right one first (at most two)
    beams: float = 0.0                  # a frame that carries a boat by its keel: the top of the beams beside it (boat_fit.py)
    neck_top: Callable = lambda q: 1.40 # … what a boat's bow may stand out over
    behind: float = 0.0                 # … and how far its stern may stand out behind the frame
    rests: Optional[Callable] = None    # rests(q, usual) -> the height of the bed when nobody says it, for the load that is on it
    states: tuple = ()                  # choices it brings under their own name ("raise"), and what they move: as ``Body``
    away: dict = field(default_factory=dict)
    rides: str = ""                     # the part of it that body and load go along with
    sinks: Callable = lambda q: 0.0     # … and how far down it stands now
    supports: Optional[Callable] = None    # supports(q) -> (where its load supports in front, … where that end stands on its own dolly, where it supports at the rear, tonnes of the front end): two ends the load holds together
    role = "frame"


@dataclass(frozen=True)
class Axle(Module):
    """One line: the axle with its arms, both sides. x = 0 its middle, z = 0 the road. The wheels are pieces of their own."""
    track: Callable = None              # track(tyre, wide) -> (middle of the outer wheel, of the inner one or 0)
    guards: bool = True                 # it has mudguards
    apart: bool = False                 # nothing runs across: each wheel on its own arm, the bed may lie lower between them
    role = "axle"


@dataclass(frozen=True)
class Stand(Module):
    """What it stands on alone: landing legs, props, a jockey wheel. x = 0 its middle, z = 0 the road; both sides."""
    at: tuple = (1.1, 4.0, 2.50)        # behind the king pin: least, most, usual
    half: float = .10                   # what it takes along the trailer, to each side
    y: float = .72                      # the middle of a leg
    loose: bool = False                 # taken away for the road, not pulled up
    couples: tuple = ("king_pin",)
    high: Callable = lambda q: 0.0      # its top above the road, when it can be the highest of an empty trailer
    role = "stand"


@dataclass(frozen=True)
class Thing(Module):
    """Something on the trailer. ``where``: side (left or right of the frame) | under (across, under the bed) | front (on the bed's front edge) | rear | edge
    (many of it along the bed) | neck (on the neck or the front of the bed)."""
    where: str = "side"
    room: Callable = lambda v: 0.0      # metres it takes along the trailer (side, under, front, neck); at the rear: how far it stands out behind
    grow: str = ""                      # its own Number that is made to fit when it is automatic
    likes: float = 0.0
    fills: bool = False                 # along what is left of the free side (side guard); ``over`` = also over the other things (skirts)
    over: bool = False
    lanes: tuple = ("side",)            # what it takes: "side" (beside the beams), "middle" (between them)
    tall: float = .60                   # how far it hangs below the bed's edge
    behind: bool = False                # it looks for its place behind the wheels first
    slots: tuple = ()                   # at the rear: "floor" (the bed's edge), "low" (under it), "hook"
    step: float = 0.0                   # along the edge: about every … metres
    joined: bool = False                # along the edge: pieces of ``step`` metres laid end to end (a rail, a tape), as many as fit, never a longer one
    high: Callable = lambda v: 0.0      # how far it stands above the bed
    special: Callable = lambda v: False             # it stands at work, not on the road (ramps down)
    states: tuple = ()                  # choices it brings under their own name ("ramps")
    couplings: Callable = lambda v: {}  # {"drawbar": (x, z)}: what can be coupled to it; x from the rear edge, z above the road
    most: int = 1
    role = "thing"


@dataclass(frozen=True)
class Body(Module):
    """What stands on the frame. x = 0 the front edge of the bed, z = 0 the bed's top (of a frame without a floor: ``Chassis.numbers["floor"]``)."""
    high: Callable = lambda v: 0.0      # above the bed
    out: Callable = lambda v: 0.0       # how far it stands out before the bed (a cooling machine)
    back: Callable = lambda v: 0.0      # … and behind it (a tipped body)
    width: Optional[float] = None       # over all; None = as wide as the bed
    conditioned: bool = False           # refrigerated: 2.60 m
    closed: bool = True                 # nothing can stand on the bed any more
    dense: float = 2.0                  # tonnes on a metre of bed when nothing is said
    edge: str = "steel"                 # the edge of the floor under it: alu | steel | painted | box
    rest: float = 0.0                   # how high above the bed a load lies on it (turning beams)
    aside: Callable = lambda v: 0.0     # at work: how far it stands out on each side of the trailer
    away: dict = field(default_factory=dict)        # {(state, its choice): {part: how far it is opened, 0 … 1}}; the first choice of a state is at rest
    within: float = 0.0                 # what its boards take from the bed's width for a load; 0 = no boards
    room: Callable = lambda v: 99.0     # how high a load under its roof can be
    bays: Callable = lambda v: 1        # in how many piles, one behind the other, a load lies in it
    height: Optional[tuple] = None      # (least, most, step, usual) of its height above the bed: the choice "body_height"; None = it has one height
    usual: dict = field(default_factory=dict)       # {"left": ("side_guard",), "width": 2.60 …}: on every trailer with this body
    special: Callable = lambda v: False             # it stands at work, not on the road (tipped)
    states: tuple = ()                  # choices it brings under their own name ("tip")
    poses: dict = field(default_factory=dict)       # {state: {option: {node: 0 … 1}}}: how far its parts go then (the first option: all at rest)
    only: dict = field(default_factory=dict)        # {state or own choice: (own choice, (its values))}: shown only then ({"drop": ("boards", ("yes",))})
    side: Callable = lambda v: 0.0      # how far it stands out beside the bed at work, on the side where it is most
    says: Callable = lambda v: ()       # what does not go together in it: ((sentence, choice, …), …)
    refuses: Callable = lambda v: ()    # what of its own choices does not go together: ((why, choices that can give way …), …)
    carries: Optional[Callable] = None  # carries(v) -> tonnes that belong to it and are its load (the cars on its decks)
    # a body that holds a long load by its round end (``Load.on`` "held": blades, towers; core/vehicles/wind_loads.py):
    hold: Optional[Callable] = None     # hold(q) -> (d, z above the bed): where the middle of the round end is
    stock: tuple = ()                   # what it is made for when nothing lies on it: as ``Load.held`` says it
    takes_along: str = ""                   # the part of it that takes the load along
    moved: Optional[Callable] = None    # moved(own choices) -> how the load goes with it, the innermost first: [("y" | "x" | "slide", hinge from the round end's middle (x, y, z), degrees or metres)]
    angles: dict = field(default_factory=dict)       # {part: (its own number, that number when the part's ``Door`` is all the way open)}
    follow: Optional[Callable] = None   # follow(v) -> {part: share}: what goes along with those by a sum of its own (the two halves of a ram)
    lets: Optional[Callable] = None     # lets(own choices) -> a sentence when it cannot hold a load as it stands now ("" = it can)
    over: Callable = lambda v: 0.0      # metres it is wide over all where it is wider than the bed
    least: float = 0.0                  # metres of bed it needs under it
    steady: Optional[Callable] = None   # steady(q) -> (tonnes, d, most): the body's own weight and its middle, what it holds at most, where they keep the trailer from tipping
    role = "body"


@dataclass(frozen=True)
class Load(Module):
    """What it carries. x = 0 the load's front, y = 0 its middle, z = 0 what it stands on."""
    size: Callable = lambda v: (1.0, 1.0, 1.0)      # metres: length, width, height
    on: str = "bed"                     # bed (the main one, else the largest) | locks | ends (held at its ends, the load is the beam) | neck | shaft (a drum between two arms: ``Lay.seat`` its place, ``Lay.laid`` its height)
    round: bool = False                 # a tube: what holds it is a saddle, not a flat beam
    feet: Callable = None               # feet(v) -> metres from its front where it stands across the trailer; None (or nothing) = on its whole length
    rails: Callable = lambda v: 0.0     # it stands on two skids along the trailer: metres from its middle to one of them
    reach: Callable = lambda v: 0.0     # metres of its front that touch nothing and may hang over a neck or a step before the bed (the arm of a digger)
    hull: Optional[Callable] = None     # a boat: hull(own choices) -> its key (id, length, beam) in ``boat_fit.SHAPES``; the pads and blocks fit themselves to it
    places: tuple = ()                  # (nothing said: in the middle)
    states: tuple = ()                  # choices it brings under their own name ("doors")
    away: dict = field(default_factory=dict)        # as ``Body.away``
    special: Callable = lambda v: False             # it stands open, not on the road
    aside: Callable = lambda v: 0.0     # … and how far it then stands out on each side
    blocks: Optional[Callable] = None   # blocks(v) -> (loads.Block, …): what it looks like from the front; None = nothing ties it down
    tie: str = "straps"                 # how it is usually tied down (loads.HOWS_SEEN)
    every: float = loads.EVERY          # metres between two straps
    spans: bool = False                 # it is stiff: on a bed that is pulled apart it may lie over the gap
    unseen: bool = False                # it takes room and weighs, and is not drawn: the user's own machine stands there
    held: Callable = lambda v: ()       # what holds it must know: ("blade", length, root, widest, bend); () = nothing
    middle: Optional[Callable] = None   # its centre of gravity, metres behind its front; None = half its length
    extent: Optional[Callable] = None    # extent(v) -> (front, rear, half the width, lowest, highest) from its place, when ``size`` does not say it (a raised blade)
    role = "load"


@dataclass(frozen=True)
class Lamps(Module):
    """The bar at the rear with every lamp, the plate and the triangles. x = 0 its outside face, z = 0 the road."""
    role = "lamps"


@dataclass(frozen=True)
class Shape(Module):
    """A shape many trailers have: ``wheel``, ``guard``, ``guard_wide``, ``flap``, ``marker``, ``head``, ``arms``, ``board``, ``bracket``, ``end_lamp``. One of each."""
    role = "shape"


# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    "floor": "the main bed's top above the road", "wide": "how wide the bed is", "long": "how long to make it: a frame from its front edge to its rear edge, a body the bed's length, a thing its place",
    "height": "a body: how high to make it", "ahead": "metres of trailer ahead of the king pin (of a drawbar: minus its length)", "rear": "from the king pin to the rear edge", "pin": "the coupling's height",
    "neck": "from the king pin to the neck's end", "neck_z": "the neck's deck above the road", "bed": "the low bed's length", "pull": "metres it is pulled out", "joint": "where it is pulled apart (() = nowhere)",
    "axles": "every line, metres behind the king pin", "lines": "how many lines", "front_lines": "… of them before the bed", "pitch": "metres between two lines",
    "tyre_r": "the tyre's outer radius", "tyre_w": "its width", "rim_r": "the rim's radius", "rim": "steel or alu", "twin": "are there two tyres a side", "track": "the middle of the outer wheel",
    "inner": "the middle of the inner one (0: none)", "many": "more than four lines: draw it plainer; 2: more than twelve, 3: such a wheel between two rows; 4: a wheel of more than 20 lines", "steered": "does this axle steer", "way": "how it is steered (STEERING)", "lifted": "is this axle lifted", "hang": "the height the axle hangs at: the beams' lower edge there", "arm_y": "the middle of its arms",
    "paint": "the frame's paint: \"chassis\" (dark) or \"body\"", "edge": "what the body wants for the floor's edge", "slope": "from the neck down to the bed: the length of the slope, 0 = a wall", "bogie_z": "the deck over the wheels of heavy modules", "seat": "where a load that is held at its ends rests: two places behind the king pin",
    "twin_gap": "from the outer tyre's middle to the inner one's (0: single)", "legs": "\"down\" or \"up\"", "ledge": "is there an edge of a bed to hang from (else arms from the beams)", "girder": "the beams: metres from the middle", "under": "their lower edge above the road",
    "top": "where it hangs or reaches: its upper end above the road", "leg_y": "the middle of a leg", "beside": "is the bed low enough for wheels beside it", "closed": "is there a closed body on the bed",
    "head_z": "the front: height of the hose heads", "lamp_z": "… of the lamps", "lamp_y": "… their middle", "bar": "… is there a beam for them", "arm": "where a marker's arm begins (0: none)",
    "gap": "a mudguard: from the tyre", "group": "a mudguard over a group: from its first to its last axle", "side": "1 on the left, -1 on the right (only when the two differ in more than their side)",
    "look": "1 = looks to the front, -1 = to the rear", "bar_long": "a drawbar's length from the eye to the bed", "turns": "metres from the eye to the axle that turns with the drawbar", "weight": "tonnes on it",
    "boat": "the boat: its key in boat_fit.SHAPES, its bow behind the king pin, its keel above the road; () = none", "beams": "the top of the beams beside a boat's keel",
    "special": "a wide or long load", "trough": "a well in the bed for steel coils: (from, to) behind the bed's front edge, how deep; () = none", "doors": "the body's rear doors: \"closed\" or \"open\"",
    "load_box": "the load: its front and rear behind the king pin, its width, its height; () = none", "body_high": "a load: how high the body's boards or stakes are (0: none)",
    "pulled": "from where to where its frame is pulled apart, behind the bed's front; () = nowhere", "bays": "a load: in how many piles it lies",
    "laid": "numbers the frame's own ``lay`` worked out for its drawing", "widen": "metres it is made wider, both sides together", "rows": "modules side by side",
    "carried": "what lies on it: (length, width, height, 1 when it is round); () = nothing", "bars": "where the load wants something across under it, metres behind the king pin; () = nothing lies there",
    "deflection": "steering angle for the parked low loader, degrees",
    "unhook": "fractions of neck and locker travel",
    "opening": "fractions of curtain, roof, door and post travel", "flaps": "pallet box flaps, left and right",
    "pack": "how high the timbers under the load are",
    "load_long": "how long a load may be: what is free of the bed", "load_wide": "… how wide: the bed", "load_high": "… how high: up to 4 m above the road",
    "load_tonnes": "… and how heavy", "ties": "how the load is tied down: core/vehicles/loads.lash",
    "held": "what a carrier holds by its round end (``Load.held``)", "axis": "… its middle above the bed", "held_at": "… and behind the king pin", "rest_at": "metres from there to where its far end rests, 0 = nowhere",
    "laden": "does it hold a load, or stand there empty",
    "stands": "how its carrier holds it now (``Body.moved``): () = as built"}


class TrailerShelf(Shelf):
    def add(self, m: Module) -> Module:
        for f in getattr(m, "states", ()):
            self.facts.setdefault(f.id, f"{f.label}: how it stands")
        return super().add(m)


SHELF = TrailerShelf(("trailer_chassis", "trailer_extras", "trailer_bodies", "trailer_loads"), FACTS)
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


# --------------------------------------------------------------------------------------------- a start
STARTS: dict = {}                       # design id -> the choices it begins with


def start(i: str, title: str, kind: str, usual: dict, weight: float = 1.0, colour: str = "RAL 9010", about: str = "", offered: bool = True, version: int = 1) -> Design:
    """A set of choices to begin with, as a design: ``DESIGN = start("semi_curtain_long", …)`` in ``designs/semi_curtain_long.py``. ``usual`` = {choice:
    value}: what is not said is as the frame and the body usually have it. A number in it holds as long as the part it belongs to is there."""
    STARTS[i] = dict(usual)
    return Design(i, title, kind, lambda sp: FRAME.layout(sp).size(), make, version=version, weight=weight, offered=offered, colour=colour, about=about, fields=(), frame=FRAME,
                  zones=lambda sp: FRAME.layout(sp).zones(), waist=lambda sp: 1.6, couplings=lambda sp: FRAME.layout(sp).couplings(), hitch=lambda sp: FRAME.layout(sp).hitch())


# --------------------------------------------------------------------------------------------- the choices
@dataclass(frozen=True)
class Tyre:
    r: float                            # outside radius
    w: float
    rim: float                          # the rim's radius
    y: float                            # the middle of the (outer) wheel under a bed of 2.55 m
    twin: float = 0.0                   # from the outer tyre's middle to the inner one's; 0 = single
    carries: float = 10.0               # tonnes on a line, as built
    label: str = ""


TYRES = {  # r = rim / 2 + width x its series, a little less for the load on it (0836d1)
    "385/65R22.5": Tyre(.532, .385, .2858, 1.02, 0, 10, "385/65 R 22.5, single"), "385/55R22.5": Tyre(.498, .385, .2858, 1.03, 0, 10, "385/55 R 22.5, single, low"),
    "445/45R19.5": Tyre(.446, .435, .2477, 1.0, 0, 10, "445/45 R 19.5, single, very low"), "295/80R22.5x2": Tyre(.507, .295, .2858, 1.1, .335, 12, "295/80 R 22.5, twin"),
    "235/75R17.5x2": Tyre(.389, .235, .2223, 1.115, .265, 12, "235/75 R 17.5, twin, small"), "215/75R17.5x2": Tyre(.383, .215, .2223, 1.02, .25, 18, "215/75 R 17.5, twin, for heavy modules"),
    "195/70R14": Tyre(.314, .195, .1778, 1.1, 0, 1.8, "195/70 R 14, for a trailer behind a car"), "155/80R13": Tyre(.289, .155, .1651, 1.12, 0, 1.0, "155/80 R 13, for a trailer behind a car"),
    "195/55R10": Tyre(.232, .195, .1270, 1.1, 0, 1.5, "195/55 R 10, small, under a low bed"), "560/60R22.5": Tyre(.606, .560, .2858, .98, 0, 9, "560/60 R 22.5, wide, for a farm"), "710/50R26.5": Tyre(.672, .710, .3366, .92, 0, 10, "710/50 R 26.5, very wide, for a farm")}
RIMS = (("steel", "Steel, painted", 3), ("alu", "Aluminium", 2))
STEERING = {  # id: (label, degrees its wheels turn, how often seen). The ids are those of core/drive_trailer.KINDS (tasks/0846/CORE-API.md, 0884b)
    "stiff": ("Stiff axles", 0, 8), "self": ("The last axle follows by itself", 27, 2), "led": ("Led by the king pin or the drawbar", 45, 1), "bogie": ("Turning bogie under the load", 60, .1),
    "lines": ("Every line steers", 55, .3), "hand": ("Steered by hand", 45, .1)}


@lru_cache(None)
def _options(role: str) -> tuple:
    return tuple(Option(m.id, m.label, m.weight) for m in modules(role))


@lru_cache(None)
def _things(*where) -> tuple:
    return tuple(Option(m.id, m.label, m.weight, m.fields) for m in modules("thing") if m.where in where)


def usual_of(design_id: str, name: str):
    return STARTS.get(design_id, {}).get(name)


@lru_cache(None)
def _one(design_id: str, i: str, label: str, options: tuple, group: str) -> Field:
    """A choice of one; what the start has is the first."""
    lead = usual_of(design_id, i)
    opts = [o if isinstance(o, Option) else Option(*o) for o in options]
    return Field(i, label, tuple(sorted(opts, key=lambda o: o.id != lead)), True, group)


@lru_cache(None)
def _several(i: str, label: str, *where) -> Several:
    return Several(i, label, _things(*where), True, "Things")


@lru_cache(None)
def _own(role: str, i: str, group: str, design_id: str = "") -> tuple:
    """The choices a module brings: ``body_height``, ``frame_slope``; what the start has is the first."""
    m = module(role, i)
    if m is None:
        return ()
    out = [replace(f, id=f"{role}_{f.id}", group=group) for f in m.fields]
    if usual_of(design_id, role) == i:
        out = [replace(f, options=tuple(sorted(f.options, key=lambda o: o.id != usual_of(design_id, f.id)))) if f.sort == "one" else f for f in out]
    if role == "body" and m.height:
        out.insert(0, Number("body_height", "Height of the body", *m.height[:3], "m", True, "Length and bed"))
    return tuple(out) + tuple(replace(f, group="Condition") for f in getattr(m, "states", ()))


@lru_cache(None)
def _of(role: str, i: str, label: str, name: str, size: tuple, group: str) -> Number:
    return Number(name, label, *size, "m", True, group)


def picked(sp: dict, role: str) -> Optional[Module]:
    """The module of this role the vehicle has; one that is not known: the start's, else the first."""
    return module(role, sp.get(role)) or module(role, usual_of(sp.get("design", ""), role)) or next(iter(modules(role)), None)


def states_of(sp: dict) -> list:
    """The things at the rear and on the neck that bring choices of their own ("ramps")."""
    out = []
    for name in ("rear", "neck_things"):
        for e in things_of(sp, name):
            m = module("thing", e[0])
            out += [f for f in getattr(m, "states", ()) if f.id not in [g.id for g in out]]
    return out


def things_of(sp: dict, name: str) -> list:
    """The things of a list as (id, {own choices}): what was chosen, else what the start, the body and the frame usually have."""
    v = sp.get(name)
    if isinstance(v, (list, tuple)):
        good = lambda i, own: (m := module("thing", i)) is not None and all(any(f.id == n and f.takes(x) for f in m.fields) for n, x in own.items())      # noqa: E731
        return [e for e in map(entry, v) if e and good(*e)]
    st = STARTS.get(sp.get("design", ""), {})
    here = st if sp.get("frame", st.get("frame")) == st.get("frame") and sp.get("body", st.get("body")) == st.get("body") else {}
    got = [entry(e) for e in here[name]] if name in here else [entry(e) for m in (picked(sp, "body"), picked(sp, "frame")) if m for e in m.usual.get(name, ())]
    return [e for k, e in enumerate(got) if e and module("thing", e[0]) and e[0] not in [x[0] for x in got[:k]]]


def pull_most(sp: dict, m: Chassis) -> float:
    n = sp.get("frame_tubes") or usual_of(sp.get("design", ""), "frame_tubes") or next((f.options[0].id for f in m.fields if f.id == "tubes"), "1")
    return m.pull[0] + m.pull[1] * (int(n) - 1 if str(n) in "123456789" else 0)


def fields(sp: dict) -> tuple:
    d, F, C, N, B, L = sp.get("design", ""), picked(sp, "frame"), picked(sp, "coupling"), picked(sp, "front"), picked(sp, "body"), picked(sp, "load")
    kind, bed, axle, front, things, load, now = GROUPS
    one = lambda i, label, options, group: _one(d, i, label, tuple(options), group)                                  # noqa: E731
    num = lambda i, label, lo, hi, step, group: _of("", "", label, i, (lo, hi, step), group)                          # noqa: E731
    pin = C.how == "fifth_wheel"
    out = [one("coupling", "Coupling", _options("coupling"), front), num("coupling_z", "Height of the coupling", *C.height[:2], .01, front),
           num("ahead", "Ahead of the king pin" if pin else "Drawbar, eye to bed", *C.ahead[:2], .01, front), one("front", "Front", _options("front"), front), *_own("front", N.id, front, d)]
    if N.length:
        out.append(num("neck", "Neck, from the king pin", *N.length[:3], front))
    if N.deck:
        out.append(num("neck_z", "Height of the neck", *N.deck[:2], .01, front))
    out += [one("frame", "Frame", _options("frame"), bed), *_own("frame", F.id, bed, d)]
    for i, label in (("length", "Length"), ("bed", "Length of the low bed"), ("floor", "Height of the bed")):
        if i in F.numbers:
            out.append(num(i, label, *F.numbers[i][:3], bed))
    out.append(num("width", "Width", *C.wide, .01, bed))
    if F.pull:
        out.append(num("pull", "Pulled out", 0.0, pull_most(sp, F), F.pull[2], bed))
    if F.widens:
        out.append(num("widen", "Made wider", 0.0, F.widens, .1, bed))
    out += [one("frame_paint", "Paint of the frame", (("dark", "Dark", 2), ("body", "As the body", 1)), bed), one("permit", "Wide or long load", (("no", "No", 1), ("yes", "Yes, with a permit", 0)), kind),
            one("long_set", "In a long combination", (("no", "No", 1), ("yes", "Yes, up to 25.25 m", 0)), kind)]
    out += [Number("axles", "Axles", 1, 20, 1, "", True, axle)]
    if F.front_lines[1] or C.turns:
        out.append(Number("axles_front", "Axles at the front", 1 if C.turns else 0, 2 if C.turns else F.front_lines[1], 1, "", True, axle))
    out += [num("spacing", "Between the axles", .75, 2.05, .01, axle), num("overhang", "Behind the last axle", .4, 6.0, .01, axle), one("axle", "Kind of axle", _options("axle"), axle),
            one("tyre", "Tyres", [(i, t.label, 3 if i.startswith("385/65") else 1) for i, t in TYRES.items()], axle), one("rim", "Rims", RIMS, axle),
            one("guards", "Mudguards", (("each", "One for each wheel", 2), ("wide", "One for the group", 2), ("none", "None", .3)), axle),
            one("lift", "Lifted", (("none", "None", 9), ("first", "The first axle", .6), ("last", "The last axle", .2), ("first_two", "The first two", .2)), axle),
            one("steering", "Steering", [(i, t[0], t[2]) for i, t in STEERING.items()], axle), Number("steered", "Axles that steer", 0, 20, 1, "", True, axle)]
    out += [one("stand", "What it stands on alone", _options("stand"), front), num("legs_at", "Legs behind the king pin", 1.1, 4.0, .01, front)]
    out += [_several("left", "On the left", "side"), _several("right", "On the right", "side"), _several("under", "Under the bed", "under"), _several("front_things", "At the front of the bed", "front"),
            _several("neck_things", "On the neck", "neck"), _several("rear", "At the rear", "rear"), _several("edge", "Along the bed", "edge")]
    out += [one("body", "Body", _options("body"), kind), *(f for f in _own("body", B.id, kind, d) if _shown(sp, B, f))]
    out += [one("load", "Load", _options("load"), load), *_own("load", L.id, load, d), *([one("lashing", "Tied down with", loads.HOWS_SEEN, load)] if L.blocks or L.unseen else []), Number("weight", "Weight of the load", 0.0, 800.0, .5, "t", False, load)]
    out.append(one("lamps", "Lamps at the rear", _options("lamps"), things))
    out.append(one("legs", "Landing legs", (("down", "Down, parked alone", 1), ("up", "Up, behind a truck", 1)), now))
    if sp.get("quality") == "full" and d == "semi_curtain_long" and B.id == "curtain":
        sliding = sp.get("body_roof") == "slide" and sp.get("body_cloth") == "straps" and sp.get("body_boards") == "no"
        box = "pallet_box" in (sp.get("under") or ())
        out += [Number(i, label, 0., 100., 1., "%", False, now) for i, label in TRAVEL
                if (box if i.startswith("pallet_") else sliding)]
    if sp.get("quality") == "full" and d == "semi_low_deep" and N.id == "goose_off":
        out += [Number(i, label, 0., 100., 1., "%", False, now) for i, label in (("detach", "Separate neck and unfold ramps"), ("locker", "Neck lockers"))]
        if sp.get("steering") == "led" and sp.get("axle") == "beam":
            out.append(Number("lock_angle", "Steering check, wheels", -45., 45., 1., "°", False, now))
    seen = {f.id for f in out}
    return (*out, *(replace(f, group=now) for f in states_of(sp) if f.id not in seen))


def _shown(sp: dict, B: Body, f) -> bool:
    """Is this choice of the body there? ``Body.only``: one that would change nothing is not."""
    name = f.id[5:] if f.id.startswith("body_") else f.id
    if name not in B.only:
        return True
    i, values = B.only[name]
    g = next(q for q in _own("body", B.id, GROUPS[4], sp.get("design", "")) if q.id == f"body_{i}")
    v = sp.get(g.id)
    return (v if v is not None and g.takes(v) else g.options[0].id) in values


TRAVEL = (("slide_left", "Left curtain"), ("slide_right", "Right curtain"), ("slide_roof", "Roof travel"),
          ("unlatch", "Open rear doors"), ("swing_posts", "Release middle posts"), ("pallet_left", "Left pallet flap"), ("pallet_right", "Right pallet flap"))


def openings(sp):
    left, right, roof, doors, posts, box_l, box_r = [(sp.get(i) or 0.) / 100 for i, _ in TRAVEL]
    side = sp.get("curtains")
    return (1. if side in ("both", "left") else left, 1. if side in ("both", "right") else right,
            1. if sp.get("roof_open") == "open" else roof, 1. if sp.get("doors") == "open" else doors, posts), (box_l, box_r)


def pose(sp: dict) -> dict:
    """Legs up, body tipped, ramps down, doors open = the other end of their ``Door``; at rest a trailer stands on its legs, ready to load."""
    out = {n: 1.0 for n, there in _AWAY if sp.get(n) == there}
    for state, ways in picked(sp, "body").poses.items():
        out.update(ways.get(sp.get(state), {}))
    for m in (picked(sp, "body"), picked(sp, "load"), picked(sp, "frame")):
        for (n, there), parts in (m.away.items() if m else ()):
            if sp.get(n) == there:
                out.update(parts)
    B = picked(sp, "body")
    if B is not None and any(sp.get(f"body_{n}") for n, _most in B.angles.values()):
        out.update(shares(B, FRAME.layout(sp).body_v()))
    if sp.get("quality") == "full" and sp.get("design") == "semi_curtain_long":
        from .trailer_bodies import _sliding
        opening, (left, right) = openings(sp)
        lay = FRAME.layout(sp)
        if lay.B.id == "curtain" and lay.body_v().roof == "slide" and lay.body_v().boards == "no" and lay.body_v().cloth == "straps":
            out.update(_sliding.motion(lay.bed_long, *opening))
        out.update(pallet_left=left, pallet_right=right)
    if sp.get("quality") == "full" and sp.get("front") == "goose_off" and sp.get("design") == "semi_low_deep":
        from .trailer_chassis import _detachable
        out.update(_detachable.travel((sp.get("detach") or 0.) / 100, (sp.get("locker") or 0.) / 100))
    return out


def shares(B: Body, v) -> dict:
    """How far each part of a body that moves by a number is opened: {part: share of its ``Door``}."""
    out = {part: (getattr(v, n) or 0.0) / most for part, (n, most) in B.angles.items()}
    return {**out, **(B.follow(v) if B.follow and any(out.values()) else {})}


_AWAY = (("legs", "up"), ("tip", "up"), ("ramps", "down"))


def rest(sp: dict) -> dict:
    """The choices the shape is made with in parts: everything stands at rest, ``pose`` says how far each part goes."""
    B = picked(sp, "body")
    still = {f.id: f.options[0].id for m in (picked(sp, "body"), picked(sp, "load"), picked(sp, "frame")) if m for f in m.states if (f.id, sp.get(f.id)) in m.away}
    still.update({f"body_{n}": None for n, _most in B.angles.values() if sp.get(f"body_{n}")})
    still.update({k: 0. for k in [*(i for i, _ in TRAVEL), "detach", "locker"] if k in sp})
    if sp.get("detach") and sp.get("lock_angle"):
        # The fixed drawing centres the steering before the lines disconnect.
        # Keep that wheel position when rebuilding the moving pieces at rest.
        still["lock_angle"] = 0.
    return {**sp, **still, **{n: {"up": "down", "down": "up"}[there] for n, there in _AWAY if sp.get(n) == there}, **{f.id: f.options[0].id for f in B.states if f.id in B.poses and f.id in sp}}


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole trailer as one model."""
    lay = FRAME.drawn(sp, split)
    m = joined(lay.full_pieces() if level == "full" else lay.pieces(), lay.axle_list(), level, split, BUDGET)
    m.boxes += lay.boxes()
    return m


# --------------------------------------------------------------------------------------------- what fits
class TrailerFrame(Frame):
    full = True
    full_designs = ("semi_low_deep", "semi_curtain_long")
    headings = GROUPS
    shelf, limits = SHELF, (BUDGET, FAR)
    order = ("edge", "neck_things", "front_things", "rear", "under", "right", "left", "guards", "lift", "weight", "legs_at", "overhang", "steered", "spacing", "rim", "stand", "neck_z", "neck", "ahead",
             "coupling_z", "body_height", "floor", "width", "pull", "widen", "steering", "axles", "axles_front", "tyre", "length", "bed", "lamps", "long_set", "permit", "axle", "front", "load", "body",
             "frame", "coupling")
    size_fields = ("body_height", "ahead", "length", "bed", "floor", "neck_z", "width", "widen", "rear", "front_things", "neck_things", "load", "pull", "axles", "permit", "body", "tip", "ramps")
    lead = ("frame", "body", "load", "front")
    keep_long = ("frame", "body", "coupling", "front")
    prefixes = ("body", "frame", "front", "load")

    def fields(self, sp) -> tuple:
        return fields(sp)

    def stays(self, keep) -> tuple:
        if not keep or keep & {"design", "coupling", "front", "frame"}:
            return ()
        return ("coupling",) if keep & {"body", "load"} else ("coupling", "frame", "body")

    def work_out(self, sp):
        """The trailer worked out; when the load is too much for the lines of axles it would have by itself, with as many more as carry it."""
        from .trailer_space import Layout
        lay = Layout(sp)
        if not lay.short or sp.get("axles") is not None:
            return lay
        for n in range(lay.n + 1, lay.F.lines[1] + 1):
            more = Layout(sp, n)
            if not more.short:
                return more if len(more.clashes) < len(lay.clashes) else lay
        return lay

    tells = ("permit",)

    def drawn(self, sp, split=False):
        if split:                                                     # (loose props are there or not: they have no hinge)
            sp = {**rest(sp), **({"legs": sp["legs"]} if "legs" in sp and picked(sp, "stand").loose else {})}
        return self.layout(sp)

    def layout(self, sp):
        return super().layout(self._words(sp, sp.get("design", "")))

    # ---- the words of the first twenty (0836d1): "length" was pushed together or pulled out
    @staticmethod
    def _words(choices: dict, design_id: str) -> dict:
        v = choices.get("length")
        if v not in ("closed", "out"):
            return choices
        out = {n: x for n, x in choices.items() if n != "length"}
        out["pull"] = (usual_of(design_id, "pulled") or 8.0) if v == "out" else 0.0
        if v == "out":
            out["permit"] = "yes"
        return out

    def read(self, sp) -> dict:
        return super().read(self._words(sp, sp.get("design", "")))

    def change(self, sp, choices) -> tuple:
        choices = self._words(choices, choices.get("design", sp.get("design", "")))
        t, said = super().change(sp, choices)
        if sp.get("frame") is not None and choices.get("design", sp.get("design")) == sp.get("design"):
            for f in self.fields(t):                                  # what went with a new frame is said too
                a, b = sp.get(f.id), t.get(f.id)
                if f.id in ("body", "front", "frame", "load") and a != b and f.id not in choices and a is not None and not any(s.startswith(f.label + ":") for s in said):
                    names = {o.id: o.label for o in f.options}
                    if names.get(a) == names.get(b):                  # ("nothing on it", with or without a bed)
                        continue
                    said.append(f"{f.label}: {_low(names.get(b, b))} instead of {_low(names.get(a, a))}: it goes with the {'frame' if f.id != 'frame' else 'body'}")
        return t, said

    def settle(self, sp, before) -> dict:
        """With another frame come the front, axles, tyres, legs and body it goes with, where those there were cannot stay."""
        out, was, F = dict(sp), before or {}, module("frame", sp.get("frame"))
        same = lambda n: out.get(n) == was.get(n)                                                                   # noqa: E731
        C, C0 = module("coupling", sp.get("coupling")), module("coupling", was.get("coupling"))
        moved = F is not None and sp.get("frame") != was.get("frame")
        if F is not None and (moved or C is not C0):
            fronts = [i for i in F.fronts if C is None or C.id in getattr(module("front", i), "couples", ())]
            if moved and not fronts and same("coupling"):              # (a frame with a neck of its own: a king pin)
                fronts = list(F.fronts[:1])
                out["coupling"] = module("front", fronts[0]).couples[0]
            for n, ok in (("front", fronts), ("axle", F.axle), ("tyre", F.tyres)):
                if ok and out.get(n) not in ok and same(n):
                    out[n] = ok[0]
            C = module("coupling", out.get("coupling"))
            stand = module("stand", out.get("stand"))
            if same("stand") and C is not None and (stand is None or C.id not in stand.couples or moved and "stand" in F.usual):
                out["stand"] = F.usual["stand"] if moved and "stand" in F.usual else next((m.id for m in modules("stand") if C.id in m.couples), "none")
        if moved and was.get("frame") is not None:
            for n in ("steering", "permit", "guards", "frame_paint", "lamps", "rim"):
                if n in F.usual and same(n):
                    out[n] = F.usual[n]
            old = module("frame", was.get("frame"))
            if same("permit") and out.get("permit") == "yes" and old is not None and old.usual.get("permit") == "yes" and "permit" not in F.usual:
                out["_try"] = True                                     # (it came with the frame that goes)
            for role in ("body", "load"):
                m = module(role, out.get(role))
                if m is not None and same(role) and not _goes(m, F):
                    out[role] = F.usual.get(role) or next(b.id for b in modules(role) if _goes(b, F))
        back = out.pop("_try", False)
        out = super().settle(out, before)
        if back and len(self.faults({**out, "permit": "no"})) <= len(self.faults(out)):
            out["permit"] = "no"
        return out

    def unlike(self, sp, name, a, b) -> float:
        x, y = module(name, a), module(name, b)
        if x is None or y is None:
            return 0.0
        return len(set(x.gives) ^ set(y.gives)) + (0 if y.weight else 5) + .1 / (y.weight + .01)

    def title(self, sp) -> str:
        lay = self.layout(sp)
        head = {"fifth_wheel": "semi-trailer", "drawbar": "drawbar trailer", "ball": "trailer behind a car"}[lay.C.how]
        body = lay.B.label if lay.B.id not in ("open", "bare") else lay.F.label      # ("Nothing on it" says little)
        more = [f"{len(lay.at.axles)} axles" if len(lay.at.axles) > 1 else "1 axle", *([lay.L.label] if lay.L.id != "none" else []), *(["pulled out"] if lay.pull else [])]
        return ", ".join([f"{body}, {head}", *(m if m[:1].isdigit() else _low(m) for m in more)])


def _goes(m, f) -> bool:
    """Does a body or a load find on this frame what it needs?"""
    return all((t[1:] not in f.gives) if t.startswith("-") else t in f.gives for t, _w in m.needs)


def _low(s) -> str:
    s = str(s)
    return s if s[:2].isupper() or s[:1].isdigit() else s[:1].lower() + s[1:]


FRAME = TrailerFrame()


def _clear():
    for f in (_options, _things, _one, _several, _own, _of):
        f.cache_clear()
    FRAME.forget()


SHELF.changed.append(_clear)
