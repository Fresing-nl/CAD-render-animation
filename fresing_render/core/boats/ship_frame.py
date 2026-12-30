"""What the modules of a boat or a ship say (task 0890a; no Blender), from 5 to 400 m. How to write one: ``tasks/0890/SHIP-API.md``.

A hull, a house, a funnel, what covers the deck, a crane, a tower, what drives her, a load: one file (or a few in one file) in ``ship_parts/``, found
by its line ``MODULE =`` / ``MODULES =``. No module knows another: each says how much room it takes, ``ship_space.py`` hands out the places and says in
a sentence what does not fit. A **type** (``Type``: "heavy transport ship") says which of them she usually has and how large she is; everything can be
changed from there. What holds for everything put together – modules, pieces, choices, giving way – is ``core/vehicles/modular.py``.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field, replace
from functools import lru_cache, partial
from typing import Callable, Optional

import numpy as np

from ..vehicles import kit
from ..vehicles.modular import LEVELS, Frame, Module, Piece, Shelf, first, small, values
from ..vehicles.spec import Field, Number as _Number, Option, Several, entry
from . import spec as SP
from .model import Model, Move
from .spec import Design

Number = partial(_Number, fine=True)     # a ship takes any value and rounds a count herself (``whole``)
GROUPS = ("Size", "Hull", "House", "Deck", "Cranes", "On deck", "Bow and stern", "On the house", "Drive", "Load")

# triangles of one shape: close, near, light; more is thinned out. The whole ship: 400,000, 80,000, 8,000, and 400 far away. A ship of few parts gives each of them more (``share``).
BUDGET = {"hull": (90000, 15000, 1700), "house": (110000, 17000, 1700), "funnel": (14000, 1800, 160), "deck": (40000, 7000, 600), "crane": (30000, 5000, 420),
          "thing": (12000, 1800, 170), "drive": (16000, 3000, 220), "load": (40000, 5000, 420), "unit": (3000, 700, 60)}
WHOLE = (400000, 80000, 8000, 400)
FAR_HULL = 230

# what a module may ask for beside its own choices: name -> what it is
FACTS = {
    "length": "her length over all", "beam": "her breadth", "depth": "from her bottom to the main deck", "draught": "how deep she lies", "afloat": "sails = high, as she travels; works = sunk deep, to work", "name": "her name", "port": "her home port",
    "holes": "hull: openings cut out of it, ((x0, x1, y0, y1, z0, z1), …)", "rails": "hull: stretches of the main deck's edge with a rail, ((x0, x1, side), …)", "busy": "hull: the rooms of what stands on its decks: no rail, no bollard there",
    "house_from": "hull: where the house begins …", "house_to": "… and ends, seen from the stern", "bed": "metres along the ship it may take", "wide": "metres across it may take",
    "place": "house: aft, fore, middle or side", "tall": "how high above the water it stands", "side": "1 to port, -1 to starboard, 0 in the middle",
    "eye": "load: (x, height) of the bridge windows and x of her bow, from where the load stands: what must stay in sight; () = no bridge", "gap": "crane: metres to the next thing its boom would meet", "heads": "crane at a side: 1 = it lies towards the bow, -1 = turned round, towards the stern (its outboard side is the other one then)",
    "spots": "drive: (x, y, z, radius, height of the hull over it) of each", "stern": "x of her stern", "roof": "thing on the house: how wide the roof is", "up": "how high the house is",
    "behind": "house and funnel: 1 when the funnel stands right behind the house"}


# --------------------------------------------------------------------------------------------- what a module says
@dataclass(frozen=True)
class Part(Module):
    """What every module of a ship says. Its own coordinates: x forward, y to port, z up; (0, 0, 0) = the middle of its foot."""
    ships: tuple = (0.0, 500.0)         # the lengths of ship it is made for
    auto: dict = field(default_factory=dict)    # {its own number: f(facts) -> value} when it is automatic
    size: Callable = lambda v: (1.0, 1.0, 1.0)  # length, breadth, height
    rooms: Optional[Callable] = None    # rooms(v) -> ((x0, x1, y0, y1, z0, z1), …): what it takes, when that is not one box
    far: str = "house"                  # the paint of its box from far away
    high: Callable = lambda v: 0.0      # its middle of weight above its foot; 0 = half its height
    away: Callable = lambda v: ()       # what of its ``mass`` does not weigh on its foot: ((x, y, z, tonnes), …), a crane's boom and what hangs from its end
    cargo: Callable = lambda v: ()      # what lies in it or hangs from it, beside its own ``mass``: (ship_goods.Cargo, …)
    holes: Callable = lambda v: ()      # what it needs cut out of the hull, boxes as ``rooms``
    limits: tuple = ()                  # its own most triangles (close, near, light) instead of its kind's in ``BUDGET``: a boat's hull carries all her deck gear
    distant: Optional[Callable] = None  # distant(v) -> what is left of it far away, a few plain boxes in its own coordinates; else its rooms in the colour ``far``
    fine: float = 1.0                   # the same at Close-up
    normal: float = 1.0                 # how many times its kind's limit it may have at Normal, when it is large or full of things; the whole ship's limit stays


@dataclass(frozen=True)
class Hull(Part):
    """``form(v)`` -> ``ship_form.Form``, from length, beam, depth, draught and its own choices. It draws in the ship's coordinates."""
    form: Callable = None
    family: str = "one"                 # one, two, tube, pontoons
    extent: Optional[Callable] = None   # extent(v) -> (from, to, half her breadth, height, depth) with what is fixed to her, when that stands out; ``rooms`` = what stands on her deck
    fairleads: Callable = lambda v: ()  # fairleads(v) -> (mooring.Lead, …), port side: where a rope may leave her (``mooring.lines``)
    clearway: Callable = lambda v: ()   # clearway(v) -> parts (never drawn): the space no rope may hang in, the way over a ramp
    asks: tuple = ("length", "beam", "depth", "draught", "name", "port", "holes", "rails", "busy", "house_from", "house_to")
    role = "hull"


@dataclass(frozen=True)
class House(Part):
    places: tuple = ("aft", "fore", "middle")
    share: float = .8                   # how much of the deck's breadth it usually takes
    roof: Callable = lambda v: (-1.0, 1.0, 1.0, 3.0)    # its free roof: from, to, half its breadth, height
    eye: Callable = lambda v: (1.0, 5.0)        # x and height of the bridge windows
    role = "house"


@dataclass(frozen=True)
class Funnel(Part):
    role = "funnel"


@dataclass(frozen=True)
class Deck(Part):
    """What lies on the main deck between house and bow: hatches, pipes, tanks. One piece for each free stretch of at least ``least`` metres."""
    least: float = 6.0
    centred: bool = True                # it lies along the middle; else it takes the largest free place, also at one side
    whole: bool = False                 # it takes the whole breadth: nobody walks beside it
    posts: Callable = lambda v: ()      # x of the places where a crane can stand in the middle
    floor: Callable = lambda v: (-v.bed / 2, v.bed / 2, v.wide / 2, 0.0)        # where a load stands: from, to, half its breadth, height; None = nowhere
    role = "deck"


@dataclass(frozen=True)
class Thing(Part):
    """Something of which there can be several. ``where``: ``fore`` / ``aft`` (on the deck's ends, in the middle), ``edge`` (at the side), ``crane``, ``top`` (the house's roof),
    ``beside`` (at the house's sides), ``stern`` (over the transom), ``bow`` (over the bow), ``through`` (its foot goes through the hull)."""
    where: str = "edge"
    pair: bool = False                  # one on each side
    most: int = 1
    likes: float = .5                   # where along the free deck, 0 = aft
    spots: Optional[Callable] = None    # spots(v, room) -> ((x, y, turn), …) when it stands in several places; room = (from, to, edge(x0, x1) = half the deck's breadth there)
    over: bool = False                  # may stand out over the side
    near: object = ""                   # a crane at the side: "aft" / "fore" or a share (0 aft, 1 fore) = its place along the deck, not shared out along it
    ways: Callable = lambda side: ((-1, -1), (1, 1))    # a crane's turns to try, the first that is free; side = 1 to port, -1 to starboard, 0 in the middle
    grow: str = ""
    role = "thing"


@dataclass(frozen=True)
class Drive(Part):
    what: str = "prop"                  # which ``Form.spots`` it takes
    count: Callable = lambda v: 1       # how many of them
    knots: float = 14.0
    role = "drive"


@dataclass(frozen=True)
class Load(Part):
    once: bool = False                  # one of it, however many free places there are
    role = "load"


@dataclass(frozen=True)
class Unit(Part):
    """A shape that is repeated: a rail, a container, a car. A module names it in ``Model.many``: one mesh, however many there are."""
    role = "unit"


SHELF = Shelf(("ship_parts",), FACTS, package=__package__)
module, modules, add, drop = SHELF.get, SHELF.list, SHELF.add, SHELF.drop


# --------------------------------------------------------------------------------------------- a type
@dataclass(frozen=True)
class Type:
    """What a new one of a type is like. ``sizes`` = real ones, ((length, beam, depth, draught), …): between them the numbers are read off a line, with one of them they grow
    with her length. ``usual`` = {choice: value, or f(length) -> value}, also ``house_front`` / ``house_back`` = where the house begins or ends; ``often`` = {choice: {option: how often}} for Random, what is not named is not drawn; ``sets`` = {list:
    ((entries, how often), …)}: which cranes, which things."""
    id: str
    label: str
    kind: str
    length: tuple                       # least, most, usual
    sizes: tuple
    usual: dict = field(default_factory=dict)
    often: dict = field(default_factory=dict)
    sets: dict = field(default_factory=dict)
    sunk: tuple = ()                    # ((length, draught), …): how deep she lies when she fills her tanks to work; she then has the choice "How deep she lies"
    limits: dict = field(default_factory=dict)  # {"beam" / "depth" / "draught": (least, most)} where a type goes beyond what a ship has
    keeps: tuple = ()                   # choices ("house", "deck") and things that make her what she is: a change of something else that would cost her one is refused
    slim: tuple = (4.0, 9.5)            # length : beam, least and most
    flat: tuple = (1.6, 6.5)            # beam : draught
    free: float = .08                   # freeboard as a share of her depth, at least
    vessel: str = "PSV"                 # the nearest of ``core/vessel_kinds``: how she moves
    knots: float = 14.0
    weight: float = 1.0
    offered: bool = False
    scheme: str = "BLUE"
    about: str = ""
    version: int = 1
    whole: tuple = ()                   # the most triangles of one of them (close, near, light) when that is not ``WHOLE``: a boat among many has less, a platform on pontoons more

    def numbers(self, L: float) -> tuple:
        """Beam, depth and draught that go with this length."""
        S = np.array(sorted(self.sizes), float)
        if len(S) == 1 or not S[0, 0] <= L <= S[-1, 0]:
            q = S[0] if L <= S[0, 0] else S[-1]
            k = L / q[0]
            return tuple(float(a * k ** e) for a, e in zip(q[1:], (.75, .6, .6)))
        return tuple(float(np.interp(L, S[:, 0], S[:, k])) for k in (1, 2, 3))


_TYPES: dict = {}


def start(t: Type) -> Design:
    """A type as a design of its kind: ``DESIGN = start(Type(…))`` in ``designs/<id>.py``."""
    _TYPES[t.id] = t
    _fixed.cache_clear()
    return Design(t.id, t.label, t.kind, lambda sp: FRAME.layout(sp).size(), make, lambda sp: FRAME.layout(sp).floats(), version=t.version, weight=t.weight, offered=t.offered, scheme=t.scheme,
                  about=t.about, frame=FRAME)


def type_of(sp: dict) -> Type:
    return _TYPES[sp["design"]]


def said(t: Type, name: str, L: float):
    """What this type usually has here at this length; None = it says nothing."""
    v = t.usual.get(name)
    return v(L) if callable(v) else v


# --------------------------------------------------------------------------------------------- the choices
LISTS = (("cranes", "Cranes", ("crane",), "Cranes"), ("stands", "On the deck", ("edge", "through"), "On deck"), ("ends", "At the bow and the stern", ("fore", "aft", "bow", "stern"), "Bow and stern"),
         ("top", "On the house", ("top", "beside"), "On the house"))
PLACES = {"aft": "Aft", "fore": "At the bow", "middle": "In the middle", "side": "At the bow, to starboard"}


@lru_cache(None)
def _fixed(design: str) -> dict:
    """The choices that are always there, the type's usual option first."""
    t = _TYPES[design]
    n = SP.get(t.kind)

    def one(i, label, options, group):
        """The choice with the usual option first and, at random, only what a type like this has."""
        lead, seen = t.usual.get(i), t.often.get(i)
        lead = lead(t.length[2]) if callable(lead) else lead
        m = {o.id: module(i, o.id) if i in GROUP_OF else None for o in options}
        fits = {n: q is None or q.ships[0] <= t.length[2] <= q.ships[1] for n, q in m.items()}    # (what is made for ships of another size comes last)
        out = [replace(o, weight=float(seen.get(o.id, 0)) if seen else float(o.id == lead) if lead is not None else o.weight * fits[o.id]) for o in options]
        return Field(i, label, tuple(sorted(out, key=lambda o: (o.id != lead, not fits[o.id]))), True, group)
    lo, hi, _ = t.length
    B, D, T = np.array(t.numbers(lo)), np.array(t.numbers(hi)), 0
    least, most = np.floor(np.minimum(B, D) * 6) / 10, np.minimum(np.ceil(np.maximum(B, D) * 16) / 10, (100, 90, 30))
    for k, n in enumerate(("beam", "depth", "draught")):
        if n in t.limits:
            least[k], most[k] = t.limits[n]
    del T, n, k
    step = .05 if hi < 60 else .1
    none = Option("none", "None", 1.0)
    out = {"size": (Number("length", "Length", lo, hi, step, "m", True, "Size"), Number("beam", "Beam", float(least[0]), float(most[0]), step, "m", True, "Size"),
                    Number("depth", "Depth to the main deck", float(least[1]), float(most[1]), step, "m", True, "Size"), Number("draught", "Draught", float(least[2]), float(most[2]), step, "m", True, "Size")),
           "afloat": (Field("afloat", "How deep she lies", (Option("sails", "High, as she travels", 2.0), Option("works", "Sunk deep, to work", 1.0)), True, "Size"),) if t.sunk else (),
           "hull": one("hull", "Hull", _options("hull"), "Hull"), "house": one("house", "House", (none, *_options("house")), "House"),
           "funnel": one("funnel", "Funnel", (none, *_options("funnel")), "House"), "deck": one("deck", "Main deck", (none, *_options("deck")), "Deck"),
           "drive": one("drive", "Propulsion", (none, *_options("drive")), "Drive"), "load": one("load", "Load", (none, *_options("load")), "Load"),
           "lists": {i: Several(i, label, tuple(Option(m.id, m.label, m.weight, m.fields) for m in modules("thing") if m.where in where), True, group) for i, label, where, group in LISTS}}
    out["funnel_at"] = one("funnel_at", "Funnel's place", (Option("house", "Behind the house"), Option("aft", "On its own, aft", 0)), "House")
    out["house_at"] = tuple((p, one("house_at", "Place", [Option(q, PLACES[q]) for q in p], "House")) for p in {m.places for m in modules("house")})
    return out


@lru_cache(None)
def _options(role: str) -> tuple:
    return tuple(Option(m.id, m.label, m.weight) for m in modules(role))


GROUP_OF = {"hull": "Hull", "house": "House", "funnel": "House", "deck": "Deck", "drive": "Drive", "load": "Load"}


@lru_cache(None)
def _own(role: str, i: str, design: str) -> tuple:
    """A module's own choices as the ship's: ``house_floors``; the type's usual option first."""
    m, t = module(role, i), _TYPES[design]
    out = []
    for f in m.fields if m else ():
        if f.sort == "number" and f.lo == f.hi:                       # (nothing to choose)
            continue
        n = f"{role}_{f.id}"
        if f.sort == "one" and n in t.usual and not callable(t.usual[n]):
            f = replace(f, options=tuple(sorted(f.options, key=lambda o: o.id != t.usual[n])))
        out.append(replace(f, id=n, group=GROUP_OF[role]))
    return tuple(out)


def chosen(sp: dict, role: str) -> Optional[Part]:
    """The module chosen for a role; None = none of it."""
    i = sp.get(role)
    if i is None:
        i = _fixed(sp["design"])[role].options[0].id
    return module(role, i)


def fields(sp: dict) -> tuple:
    k, d = _fixed(sp["design"]), sp["design"]

    def of(role):
        m = chosen(sp, role)
        return (k[role], *(_own(role, m.id, d) if m else ()))
    h = chosen(sp, "house")
    house = (*of("house"), *((dict(k["house_at"])[h.places], HOUSE_X) if h else ()))
    L = k["lists"]
    return (*k["size"], *k["afloat"], *of("hull"), *house, *of("funnel"), *((k["funnel_at"],) if chosen(sp, "funnel") else ()), *of("deck"), L["cranes"], L["stands"], L["ends"], L["top"], *of("drive"), *of("load"))


HOUSE_X = Number("house_x", "From the middle of the ship", -200, 200, .1, "m", True, "House")


# --------------------------------------------------------------------------------------------- hulls
@lru_cache(4000)
def _form(i: str, version: int, key: str):
    m = module("hull", i)
    from ..vehicles.modular import Values
    return m.form(Values(m, json.loads(key)))


def form(v):
    """The hull's lines of these values: worked out once."""
    m = v._module
    got = {n: x for n, x in v._got.items() if n in ("length", "beam", "depth", "draught") or any(f.id == n for f in m.fields)}
    return _form(m.id, m.version, json.dumps(got, sort_keys=True))


# --------------------------------------------------------------------------------------------- shapes
def slim(parts, most: int) -> list:
    """Parts within ``most`` triangles: the largest are thinned, then the smallest details go."""
    for _ in range(3):
        if kit.triangles(parts) <= most:
            return parts
        parts = kit.within(parts, most, keep=("LETTERS", "NAME"), skin=())
    if kit.triangles(parts) > 1.6 * most:                             # what is smallest goes first
        size = [float(np.linalg.norm(np.ptp(p.V, 0))) * (4 if p.lamp or p.mat in ("glass", "hull", "house") else 1) for p in parts]
        n, gone = kit.triangles(parts), set()
        for k in np.argsort(size):
            if n <= 1.6 * most:
                break
            if not parts[k].lamp:
                gone.add(int(k))
                n -= len(parts[k].T)
        parts = [p for k, p in enumerate(parts) if k not in gone]
    n = kit.triangles(parts)
    if n > most:
        f = most / n
        parts = [p if p.lamp or len(p.T) < 16 else kit.thinned(p, max(.12, f * .96)) for p in parts]
    return parts


def _seams(parts):
    """Match the two subdivisions of a straight paint line cut by separate solids."""
    mesh = kit.join(parts)
    _, first, ids = np.unique(mesh.V.round(7), axis=0, return_index=True, return_inverse=True)
    V = mesh.V[first]
    T = ids.reshape(-1)[mesh.T]
    edges = T[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    a, b = np.sort(edges, axis=1).T
    _, first, count = np.unique(a * len(V) + b, return_index=True, return_counts=True)
    free = first[count == 1]
    ends = np.unique(edges[free])
    # A long edge may face several shorter ones. Split only the boundary triangles.
    cuts = {}
    for i in free:
        x, y = edges[i]
        d = V[y] - V[x]
        u = (V[ends] - V[x]) @ d / (d @ d)
        hit = (u > 1e-8) & (u < 1 - 1e-8) & (np.linalg.norm(V[ends] - V[x] - u[:, None] * d, axis=1) < 1e-7)
        if hit.any():
            cuts.setdefault(i // 3, []).append((i % 3, V[ends[hit][u[hit].argsort()]]))
    offset, result = 0, []
    matched = V[ids.reshape(-1)]
    start = 0
    for p in parts:
        p = replace(p, V=matched[start:start + len(p.V)])
        start += len(p.V)
        extra, normals, faces, gone = [], [], [], []
        for index, lines in cuts.items():
            k = index - offset
            if not 0 <= k < len(p.T):
                continue
            gone.append(k)
            corners = p.T[k]
            centre = len(p.V) + len(extra)
            extra.append(p.V[corners].mean(0))
            normals.append(p.N[corners].mean(0))
            ring = []
            split = dict(lines)
            for side, a in enumerate(corners):
                ring.append(a)
                for point in split.get(side, ()):
                    ring.append(len(p.V) + len(extra))
                    extra.append(point)
                    normals.append(p.N[a])
            faces.extend((centre, a, b) for a, b in zip(ring, ring[1:] + ring[:1]))
        offset += len(p.T)
        if extra:
            N = np.array(normals)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
            p = replace(p, V=np.vstack([p.V, extra]), T=np.vstack([np.delete(p.T, gone, axis=0), faces]), N=np.vstack([p.N, N]))
        result.append(p)
    return result


def _plating(parts, limit):
    """Collapse edges across all colours together, then restore the paint at each face centre."""
    if kit.triangles(parts) <= limit:
        return parts
    mesh = kit.join(parts)
    V, T = kit.weld(mesh.V, mesh.T, 1e-7)
    V, T = kit.decimate(V, T, limit)
    nearest = kit.BVHTree.FromPolygons(mesh.V.tolist(), mesh.T.tolist(), all_triangles=True).find_nearest
    owner = np.repeat(np.arange(len(parts)), [len(p.T) for p in parts])
    paint = owner[[nearest(c)[2] for c in V[T].mean(1)]]
    return [kit.part(p.name, p.mat, V, T[paint == i], 35, p.node) for i, p in enumerate(parts) if i in paint]


def _hull_parts(parts, most):
    hull = [p for p in parts if p.name.startswith("HULL ")]
    if not hull:
        return slim(parts, most)
    if any(p.mat in ("belly", "topside", "brow", "leg", "leg_wet", "deckbox") for p in hull):
        hull = _seams(hull)
    details = [p for p in parts if not p.name.startswith("HULL ")]
    room = max(int(.60 * most), most - kit.triangles(details))
    hull = _plating(hull, room)
    return hull + slim(details, max(1, most - kit.triangles(hull)))


def may(p, level: str) -> int:
    """The triangles one shape of this module may have, before its share of what the ship has to spare."""
    k = LEVELS.index(level)
    return int((p.module.limits or BUDGET[p.kind])[k] * getattr(p.module, {0: "fine", 1: "normal"}.get(k, ""), 1.0))


def share(pieces: list, level: str, count=None, whole: tuple = ()) -> float:
    """How much more or less than its limit each shape may have: a ship of few parts has triangles to spare, one with everything on her must save.
    In steps, so that shapes stay shared. ``count(piece, more)`` -> how many triangles it has then. ``whole`` = the whole ship's limits when her type has its own."""
    k = LEVELS.index(level)
    top = (whole or WHOLE)[k]
    used = sum(may(p, level) for p in {p.key: p for p in pieces}.values())
    more = max(1, math.floor(2 * top * .97 / max(used, 1))) / 2
    if count is not None:
        more = max(more, 1.0)                                          # most shapes stay under what they may have: what counts is what is drawn
    if count is not None and sum(may(p, level) for p in pieces) * more > top:
        for more in (q for q in (more, 1.0, .75, .5, .35, .25) if q <= more):
            if sum(count(p, more) for p in pieces) <= top:
                break
    return more


def model_of(p: Piece, level: str, more: float = 1.0) -> Model:
    """The module's shape in its own coordinates, within its limit."""
    if level == "close" and not p.module.close:
        level = "near"
    with kit.at_level(level):
        m = p.module.make(p.v.at(level, False))
        reduce_parts = _hull_parts if p.kind == "hull" else slim
        m.parts = reduce_parts(m.parts, int(may(p, level) * more))
    return m


def turned(a, p: Piece, move=True) -> tuple:
    return tuple(float(c) * s + (t if move else 0.0) for c, s, t in zip(a, (*p.turn, 1), p.at))


def new_names(names, taken: set) -> dict:
    """{name: its name on this ship}: the second "crane_slew" is "crane_slew_2"."""
    out = {}
    for n in names:
        k, q = 1, n
        while q in taken:
            k += 1
            q = f"{n}_{k}"
        taken.add(q)
        out[n] = q
    return out


def placed(m: Model, p: Piece, taken: set, lamps: set) -> Model:
    """The shape where it stands, its moving parts and lamps with names of their own."""
    R, t, flip = np.diag([*p.turn, 1.0]), np.array(p.at, float), p.turn[0] * p.turn[1] < 0
    node, lamp = new_names(sorted(m.moves), taken), new_names([q.name for q in m.lamps], lamps)
    parts = []
    for q in m.parts:
        r = q.moved(R, t, node=node.get(q.node, q.node))
        a, _, b = r.lamp.rpartition(":")
        r.lamp = f"{lamp[a]}:{b}" if a else r.lamp
        parts.append(r)
    moves = {}
    for n, q in m.moves.items():
        ax = np.array(turned(q.axis, p, False))
        lo, hi = q.lo, q.hi
        if flip and q.how == "turn":                                   # mirrored: a turn goes the other way about the mirrored axis
            ax = -ax
        moves[node[n]] = replace(q, at=turned(q.at, p), axis=tuple(ax), lo=lo, hi=hi, on=node.get(q.on, q.on), to=node.get(q.to, q.to))
    many = []
    for i, own, P in m.many:
        Q = np.array(P, float).reshape(-1, 4).copy()
        a = Q[:, 3].copy()
        Q[:, :3] = Q[:, :3] @ R.T + t
        Q[:, 3] = np.arctan2(np.sin(a) * p.turn[1], np.cos(a) * p.turn[0])
        many.append((i, own, Q))
    return Model(parts, m.hull, [replace(q, name=lamp[q.name], at=turned(q.at, p), aim=turned(q.aim, p, False)) for q in m.lamps], moves,
                 [(turned(a, p), turned(n, p, False), w, h) for a, n, w, h in m.logo], (), many)


def unit(i: str, own: dict) -> Piece:
    m = module("unit", i)
    return Piece(m, values(m, own, {}), (0, 0, 0), kind="unit")


def joined(lay, level: str, units: bool = False) -> Model:
    """The whole ship as one model. ``units``: the repeated shapes drawn too, each of them (tests, pictures); else they stay in ``many``."""
    if level == "far":
        return far(lay)
    out, taken, lamps = Model([]), set(), set()
    pieces = lay.pieces()
    kept = {}

    def shape(p, more):
        if (p.key, more) not in kept:
            kept[p.key, more] = model_of(p, level, more)
        return kept[p.key, more]
    more = share(pieces, level, lambda p, q: kit.triangles(shape(p, q).parts), lay.type.whole)
    for p in pieces:
        m = placed(shape(p, more), p, taken, lamps)
        out.parts += m.parts
        out.lamps += m.lamps
        out.moves.update(m.moves)
        out.logo += m.logo
        out.many += m.many
        out.hull = out.hull or m.hull
    out.deck = lay.free_deck()
    if units:
        for i, own, P in out.many:
            shape = model_of(unit(i, own), level).parts
            for x, y, z, a in P:
                c, s = math.cos(a), math.sin(a)
                out.parts += [q.moved(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (x, y, z)) for q in shape]
        out.many = []
    return out


def far(lay) -> Model:
    """Her from far away: the hull and a box for each thing, at most 400 triangles."""
    f = lay.form
    solid = f.solid((5, 13))
    parts = _plating(f.skin(solid, 40.0), FAR_HULL)
    # Narrow gaps between catamaran hulls can stop the edge collapses early.
    for fraction in (.0005, .001, .002, .004, .008):
        if kit.triangles(parts) <= WHOLE[3] - 48:
            break
        parts = _plating(f.skin(solid.simplify(f.length * fraction), 40.0), FAR_HULL)
    for q in (lay.hull_put, *lay.puts):
        if q.module.distant is not None:
            got = [p.moved(np.diag([*q.turn, 1.0]), q.at) for p in q.module.distant(q.v)]
            parts += got if kit.triangles(parts) + kit.triangles(got) <= WHOLE[3] else []
    room = max(0, (WHOLE[3] - kit.triangles(parts)) // 12)
    boxes = sorted(((b, q.module.far) for q in lay.puts for b in q.boxes if q.module.role not in ("hull", "drive") and q.module.distant is None), key=lambda q: -(q[0][1] - q[0][0] + q[0][3] - q[0][2]) * (q[0][5] - q[0][4]))
    for b, mat in boxes[:room]:
        parts.append(kit.rbox("FAR", mat, (b[1] - b[0], b[3] - b[2], b[5] - b[4]), ((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2), 0, 0))
    return Model(parts, (), [], {}, [], lay.free_deck())


def make(sp: dict, level: str = "near") -> Model:
    return joined(FRAME.layout(sp), level)


def shifted(m: Model, d) -> Model:
    """A model drawn elsewhere, moved: for a module that was drawn in a ship's coordinates."""
    d = np.array(d, float)

    def on(a):
        return tuple(float(x) for x in np.array(a, float) + d)
    return Model([p.moved(np.eye(3), d, node=p.node) for p in m.parts], m.hull, [replace(q, at=on(q.at)) for q in m.lamps], {n: replace(q, at=on(q.at)) for n, q in m.moves.items()},
                 [(on(a), n, w, h) for a, n, w, h in m.logo], m.deck, [(i, own, np.array(P, float) + [*d, 0]) for i, own, P in m.many])


# --------------------------------------------------------------------------------------------- what fits
def usual_things(lay, name) -> tuple:
    """The things a ship like this one usually has in a list."""
    return tuple(said(lay.type, name, lay.length) or ())


def whole(f) -> bool:
    """Is it a number of things?"""
    return f.sort == "number" and f.step == 1 and not f.unit


def refused(f, v) -> str:
    """Why a field does not take this, in a sentence."""
    def number(q, x, name=""):
        lo, hi = (f"{e:g}" for e in (q.lo, q.hi))
        unit = f" {q.unit}" if q.unit else ""
        said = f"{x:g}{unit}" if isinstance(x, (int, float)) and not isinstance(x, bool) else f"'{str(x)[:40]}'"
        return f"{name}{q.label}: from {lo} to {hi}{unit}, not {said}"
    if f.sort == "number":
        return number(f, v)
    if f.sort != "several":
        return f"{f.label}: this app does not know '{str(v)[:40]}'"
    if not isinstance(v, (list, tuple)):
        return f"{f.label}: '{str(v)[:40]}' is not a list of things"
    for x in v:
        if f.takes([x]):
            continue
        e = entry(x)
        if e is None:
            return f"{f.label}: '{str(x)[:40]}' is not a thing with its choices"
        o = f.option(e[0])
        if o is None:
            m = module("thing", e[0]) if isinstance(e[0], str) else None
            return f"{f.label}: the {small(m.label)} has another place than this list" if m is not None else f"{f.label}: this app does not know '{str(e[0])[:40]}'"
        for n, q in e[1].items():
            g = next((g for g in o.fields if g.id == n), None)
            if g is None:
                return f"{o.label}: it has no choice '{str(n)[:40]}'"
            if not g.takes(q):
                return number(g, q, f"{o.label}: ") if g.sort == "number" else f"{o.label}: {g.label}: this app does not know '{str(q)[:40]}'"
    return f"{f.label}: at most {f.most}, not {len(v)}"


class ShipFrame(Frame):
    shelf = SHELF
    words = SP
    noun = "ship"
    limits = (BUDGET, {})
    order = ("top", "ends", "load", "stands", "cranes", "funnel_at", "funnel", "house_x", "house_at", "deck", "draught", "depth", "beam", "drive", "house", "length", "hull")
    lead = ("hull", "deck", "house", "house_at", "funnel")
    prefixes = ("hull", "house", "funnel", "deck", "drive", "load")

    def fields(self, sp) -> tuple:
        return fields(sp)

    def work_out(self, sp):
        from .ship_space import Layout
        return Layout(sp)

    def why_not(self, sp, name, option) -> str:
        f = self.field(sp, name) if name != "design" else None
        if f is not None:
            v = [option] if f.sort == "several" and entry(option) is not None else option
            if not f.takes(v):
                return refused(f, v)
        why = super().why_not(sp, name, option).replace("This vehicle", f"This {self.noun}")
        if not why and name != "design" and type_of(sp).keeps:         # (it would fit, but take her house with it: see ``_keeps``)
            try:
                self.change(sp, {name: [*self.layout(sp).listed(name), option] if any(name == i for i, *_ in LISTS) else option})
            except ValueError as e:
                why = str(e)
        return why

    def change(self, sp, choices) -> tuple:
        """``Frame.change``, and what of her usual things found no place any more. What a field does not take is refused with what it takes."""
        if choices.get("afloat") is not None and choices["afloat"] != sp.get("afloat") and "draught" not in choices and sp.get("draught") is not None:
            sp = {**sp, "draught": None}                               # (sunk or not is a draught: one chosen before goes)
        t = self.settle({**sp, **choices}, sp) if choices.get("design", sp.get("design")) == sp.get("design") else {**sp, **choices}
        for n, v in list(choices.items()):
            f = self.field(t, n)
            if f is not None and not f.takes(v):
                raise ValueError(refused(f, v))
            if f is not None and whole(f) and v is not None:
                choices = {**choices, n: round(v)}
        got, said = self._change(sp, choices)
        back = [f.label for f in self.fields(got) if f.id not in choices and sp.get(f.id) is not None and got.get(f.id) != sp[f.id] and sp[f.id] != first(f)]
        return got, [f"{', '.join(back)}: as this ship usually has {'them' if len(back) > 1 else 'it'} again: {q.split(': ', 1)[-1]}" if q.startswith("The other choices") and back else q for q in said]

    def _change(self, sp, choices) -> tuple:
        if choices.get("design", sp.get("design")) != sp.get("design") or not set(choices) - {"paint", "dirt", "state", "seed", "made", "name", "port"}:
            return super().change(sp, choices)
        had = self.layout(sp)                                          # (before: the result's fields may be others)
        got, said = super().change(sp, choices)
        now = self.layout(got)
        self._keeps(sp, choices, had, now, got, said)
        for i, *_ in LISTS:
            if sp.get(i) is not None or got.get(i) is not None:
                continue
            a, b = ([entry(e)[0] for e in lay.listed(i)] for lay in (had, now))
            for q in dict.fromkeys(a):
                gone = a.count(q) - b.count(q)
                if gone > 0:
                    m, many = module("thing", q), a.count(q) > 1
                    lo, hi = m.ships
                    usual = [entry(e)[0] for e in usual_things(now, i)]
                    why = f"it is for ships of {lo:g} to {hi:g} m" if not lo <= now.length <= hi else f"a ship of {now.length:g} m like this usually has none" if q not in usual else "there is no free place for " + ("them" if gone > 1 else "it") + " now"
                    said.append(f"{m.label}{': ' + ('all ' + str(gone) if gone == a.count(q) else f'{gone} of {a.count(q)}') if many else ''} went: {why}")
        return got, said

    def _keeps(self, sp, choices, had, now, got, said):
        """What makes her what she is does not go for a smaller choice: that one is refused, with the reason."""
        for q in type_of(sp).keeps:
            if q in choices or "length" in choices:
                continue
            f = self.field(sp, q)
            if f is not None:
                a, b = had.one(q), now.one(q)
                lost = next((o.label for o in f.options if o.id == a), a) if a != b else ""
            else:
                name = next((i for i, *_ in LISTS if any(entry(e)[0] == q for e in had.listed(i))), "")
                lost = module("thing", q).label if name and name not in choices and sum(entry(e)[0] == q for e in now.listed(name)) < sum(entry(e)[0] == q for e in had.listed(name)) else ""
            if lost:
                n, v = next(iter(choices.items()))
                g = self.field(sp, n) or self.field(got, n)
                v = next((o.label for o in getattr(g, "options", ()) or () if o.id == v), "") if isinstance(v, str) else f"{v:g} {getattr(g, 'unit', '')}".strip() if isinstance(v, (int, float)) else ""
                why = next((re.sub(r"^.*? instead of .*?: ", "", t) for t in said if ": " in t), "")
                what = f"{g.label}: {v}" if v else "This"
                raise ValueError(f"{what} does not fit, for '{lost}' would have to go" + (f": {why}" if why else ""))

    def title(self, sp) -> str:
        return f"{type_of(sp).label}, {self.layout(sp).length:.0f} m"

    def random(self, sp, seed, held) -> dict:
        """First how long she is, then the rest among what fits a ship of that length; the lists from the type's ``sets``."""
        t = type_of(sp)
        lo, hi, usual = t.length
        sp = self.read(sp)
        if held("length") is None:
            u = SP.number(seed, "length")
            L = usual + (hi - usual) * (2 * u - 1) ** 1.5 if u > .5 else usual - (usual - lo) * (1 - 2 * u) ** 1.5
            sp["length"] = round(L, 1)
        for n, options in t.sets.items():
            if held(n) is None:
                k = SP.pick(seed, n, [(i, w) for i, (_e, w) in enumerate(options)])
                sp[n] = [e if isinstance(e, str) else list(e) for e in options[k][0]]
        out = super().random(sp, seed, held)
        return out


FRAME = ShipFrame()


def _clear():
    for f in (_options, _fixed, _own, _form):
        f.cache_clear()
    FRAME.forget()


SHELF.changed.append(_clear)
__all__ = ["Deck", "Design", "Drive", "Funnel", "Hull", "House", "Load", "Move", "Model", "Thing", "Type", "Unit", "entry", "first", "small", "start"]
SHELF.load()                                                           # (last: the modules import this file)
