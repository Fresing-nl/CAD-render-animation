"""Vehicles put together from modules: what holds for every kind of vehicle (task 0883a; no Blender).

Trucks: ``truck_frame.py`` (what a truck's modules say), ``truck_space.py`` (where they go). Trailers get the same in 0884a.

A **module** is one part to choose: a cab, a body, a tank. Its file has a line ``MODULE = …`` or ``MODULES = (…)`` and is found by its name on a
``Shelf`` = the folders of one kind of vehicle. A module draws itself in **its own coordinates**, from the values it asked for (``Values``)
and nothing else, so equal values are one shape: vehicles that share a wheel or a cab share its mesh. ``Piece`` = a shape and where it stands.

**Four levels** (``tasks/0885-simple-and-detailed-vehicles.md``): ``close`` 1 – 5 m, ``near`` 5 – 25 m, ``light`` 25 – 120 m, ``far`` beyond. A
module draws once, for ``close``; for ``near`` it leaves out what stands behind ``if v.close:`` and is thinned to its limit; ``light`` is the outline
(``if v.near:`` is what both better ones have).

**Full** (task 1017a, ``tasks/1017/FULL-API.md``): one more above ``close``, made only when somebody asks for it and not a distance: nothing is left
out because it is hidden. A module that has more to show says ``full=True`` and draws it behind ``if v.full:``; one that does not shares its Close-up.

``Frame`` answers ``spec.py`` for a design put together: which choices there are, what fits, what gives way when something new is chosen.
"""
from __future__ import annotations

import hashlib
import importlib
import copy
import json
import os
import re
from threading import RLock
from dataclasses import dataclass, field, replace
from typing import Callable, Optional

import numpy as np

from . import kit, spec as SP
from .spec import entry

LEVELS = ("close", "near", "light", "far")
FULL = "full"                           # never in ``LEVELS``: those go by the distance and have a limit each in every ``budget``
# the most triangles of one thing at "Full", by its ``Piece.kind``; the rest keep their Close-up limit. ("inside" and "behind": one slot of a cab.)
FULL_MOST = {"cab": 300000, "wheel": 30000, "body": 120000, "crane": 90000, "thing": 30000, "axle": 60000, "rails": 80000, "part": 20000, "inside": 45000, "behind": 45000}
_LINE = re.compile(r"^MODULES?\s*[:=]", re.M)
_FACT = re.compile(r"^FACTS\s*[:=]", re.M)


# --------------------------------------------------------------------------------------------- a module
@dataclass(frozen=True)
class Module:
    id: str                             # never changes: saved projects name it
    label: str
    make: Optional[Callable] = None     # make(v) -> kit.Model, in the module's own coordinates
    version: int = 1                    # raise it when the shape gets better: vehicles that stand somewhere keep the old one
    weight: float = 1.0                 # how often it is seen; 0 = never at random
    asks: tuple = ()                    # what of the vehicle its shape depends on (the shelf's ``facts``)
    fields: tuple = ()                  # choices of its own: ``v.length``; on a truck ``body_length``
    needs: tuple = ()                   # what must be there: ((tag, "why not, in a sentence"), …); "-tag" = must not be there
    gives: tuple = ()                   # the tags it brings
    mass: object = 0.0                  # tonnes, or mass(v)
    moving: dict = field(default_factory=dict)      # {node: plain name} of what moves in it: {"ramps": "Ramps"}
    spots: Optional[Callable] = None    # spots(v) -> [spots.Spot]: where the user's own logo goes besides the flat sides
    budget: tuple = ()                  # triangles (close, near, light) when it needs others than its kind's: a large smooth casting; or a function of its values (a finished look's own wheel); () = its kind's
    close: bool = True                  # False: it has no Close-up yet, the level above ``light`` is then ``near``
    full: bool = False                  # True: it draws more at "Full" (``if v.full:``); False: its Close-up stands there
    role = "thing"

    def tonnes(self, v) -> float:
        return float(self.mass(v) if callable(self.mass) else self.mass)


class Values:
    """What a module draws from: its own choices, what it asked for, and ``level`` / ``close`` / ``near`` / ``split``. Asking for more is an
    error, so that equal values always mean one shape."""
    says: dict = {}                     # the texts of its own (``words.piece``): they stand beside the shape
    def __init__(self, module: Module, got: dict, level="near", split=False):
        self.__dict__.update(got)
        self._module, self._got = module, got
        self.level, self.split, self.close, self.near, self.full = level, split, level in ("close", FULL), level != "light", got.get("full", level == FULL)      # (a ship's hull has a choice of that name: its own)

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        raise AttributeError(f"module '{self._module.id}': it did not ask for '{name}' (asks={self._module.asks})")

    def pick(self, close, near, light):
        """A number for each level: ``v.pick(48, 24, 8)`` corners."""
        return close if self.close else near if self.near else light

    def key(self) -> str:
        return json.dumps(self._got, sort_keys=True, separators=(",", ":"))

    def at(self, level, split) -> "Values":
        return Values(self._module, self._got, level, split)


def plain_number(x):
    return round(float(x), 4) if isinstance(x, (float, np.floating)) else tuple(plain_number(i) for i in x) if isinstance(x, (list, tuple)) else x


def first(f):
    """What a choice is when nothing was said: the first of a list; automatic."""
    return f.options[0].id if f.sort == "one" else None


@dataclass(frozen=True)
class Fact:
    """Something of the vehicle a module may ask for, said in a file on the shelf (often the module's own): ``FACTS = {"floor": Fact("the
    loading floor above the frame", lambda lay: lay.floor_at, 0.12)}``. ``how`` = worked out from the layout when a module asks; what the
    layout does not know yet (an ``AttributeError``) is not said. ``example`` = for the tests that draw every module by itself."""
    what: str
    how: Callable
    example: object = None


def _known(n, facts) -> tuple:
    """(value,) of a fact, () = not known. ``facts["@"]`` = (the shelf, the layout): there the facts said in files are found."""
    if n in facts:
        return (plain_number(facts[n]),)
    shelf, lay = facts.get("@", (None, None))
    if shelf is None or n not in shelf.said:
        return ()
    try:
        return (plain_number(shelf.said[n].how(lay)),)
    except AttributeError as e:
        if e.obj is lay or e.obj is None:                             # (not worked out yet, or this vehicle has no such thing; a slip in the fact's own line is said)
            return ()
        raise


def values(m: Module, own: dict, facts: dict) -> Values:
    """``own`` = the module's choices, ``facts`` = the vehicle's; only what the module asked for goes in."""
    got = {n: _known(n, facts) for n in m.asks}
    out = Values(m, {**{n: v[0] for n, v in got.items() if v}, **{f.id: plain_number(own.get(f.id, first(f))) for f in m.fields if f.sort != "text"}})
    if any(f.sort == "text" for f in m.fields):                       # (what is written on it changes no shape: ``words.py``)
        out.__dict__["says"] = {f.id: own.get(f.id) for f in m.fields if f.sort == "text"}
    return out


# --------------------------------------------------------------------------------------------- where the modules are found
class Shelf:
    """The modules of one kind of vehicle: ``folders`` of this package, looked through in this order. ``once`` = folders whose module stays
    away when an earlier folder has one of the same role and id. ``facts`` = {name: what it is}: what a module may ask for; more of them come
    from the files in the folders with a line ``FACTS = {name: Fact(...)}``. ``package`` = where the folders lie, when not here
    (``core/boats``)."""
    def __init__(self, folders: tuple, facts: dict, once: tuple = (), package: str = __package__):
        self.package = package
        self.folders, self.facts, self.once, self._all, self.changed, self.said = folders, facts, once, {}, [], {}
        self._pending = False
        self._lock = RLock()
        self._building = False

    def add(self, m: Module) -> Module:
        """Take a module in; a used id is refused. (Tests add their own.)"""
        if self.package == __package__ and not self._building:
            SP._complete()  # a test addition must not become a built-in design
        got = self.all.setdefault(m.role, {})
        if m.id in got:
            raise ValueError(f"{m.role} '{m.id}' is there already")
        bad = [a for a in m.asks if a not in self.facts]
        if bad:
            raise ValueError(f"{m.role} '{m.id}' asks for '{bad[0]}': there is no such fact")
        if {f.id for f in m.fields} & (set(m.asks) | {"close", "near", "split", "level", "pick", "key", "at"} | ({"full"} if m.full else set())):
            raise ValueError(f"{m.role} '{m.id}': a choice of its own has the name of a fact")
        got[m.id] = m
        self.clear()
        return m

    def drop(self, role: str, i: str) -> None:
        if self.package == __package__:
            SP._complete()
        self.all.get(role, {}).pop(i, None)
        self.clear()

    def clear(self) -> None:
        """Forget what was worked out from the modules (``changed`` = what else to call then)."""
        for f in self.changed:
            f()

    def files(self, line=_LINE) -> list:
        """(folder, file) of every module file, in name order."""
        out, here = [], os.path.dirname(os.path.abspath(importlib.import_module(self.package).__file__))
        for folder in self.folders:
            path = os.path.join(here, folder)
            for f in sorted(os.listdir(path)) if os.path.isdir(path) else ():
                if f.endswith(".py") and not f.startswith("_"):
                    with open(os.path.join(path, f), encoding="utf-8") as h:
                        if line.search(h.read()):
                            out.append((folder, f[:-3]))
        return out

    def say(self, name: str, fact: Fact, where: str = "a test") -> None:
        """Take a fact in; a name that is there already is refused."""
        if name in self.facts:
            raise ValueError(f"the fact '{name}' of {where} is there already: {self.facts[name]}")
        self.facts[name], self.said[name] = fact.what, fact

    def load(self) -> None:
        """Keep facts available to the frame. Import the parts only when consulted."""
        for folder, name in self.files(_FACT):
            for n, f in importlib.import_module(f"{self.package}.{folder}.{name}").FACTS.items():
                self.say(n, f, f"{folder}/{name}.py")
        self._pending = True

    @property
    def all(self) -> dict:
        if self._pending:
            with self._lock:
                if self._pending:
                    # A failed import must not leave half a family for a retry.
                    # Keep subclass add() rules but invalidate caches just once.
                    staging = copy.copy(self)
                    staging._pending = False
                    staging._building = True
                    staging.changed = []
                    staging._parts()
                    self._all = staging._all
                    self._pending = False
                    self.clear()
        return self._all

    def _parts(self) -> None:
        self._all = {}
        for folder, name in self.files():
            mod = importlib.import_module(f"{self.package}.{folder}.{name}")
            for m in getattr(mod, "MODULES", None) or (mod.MODULE,):
                if not (folder in self.once and m.id in self.all.get(m.role, {})):
                    self.add(m)

    def get(self, role: str, i) -> Optional[Module]:
        return self.all.get(role, {}).get(i) if isinstance(i, str) else None

    def list(self, role: str) -> list:
        """All of a role, the most common first."""
        return sorted(self.all.get(role, {}).values(), key=lambda m: (-m.weight, m.id))


# --------------------------------------------------------------------------------------------- shapes in their places
@dataclass
class Piece:
    """One shape and where it stands: ``turn`` = (1, 1), (-1, -1) = turned half round, (1, -1) = the other side. ``node`` = what its parts
    called "body" move with (a wheel). ``kind`` = whose limit of triangles it has."""
    module: Module
    v: Values
    at: tuple
    turn: tuple = (1, 1)
    node: str = "body"
    kind: str = ""
    prefix: str = ""                    # before the names of its own moving parts, when a vehicle has several of it: "axle2." + "beam"
    shelf: str = ""                     # "truck" or "van", for what both shelves may have under one id
    mirrored: bool = False              # a shape of its own for the other side: it has an indicator, left and right differ in more than place
    tag: str = ""                       # added to the names of what moves in it: the same door shape twice on one bus is "leaf_a_1" and "leaf_a_2"
    hinge: Optional[kit.Door] = None    # ``node`` is a body of its own that turns about this (the rear half of a bus that bends)
    on: str = ""                        # what ``node`` goes along with (a wheel of that half)
    says: tuple = ()                    # the texts of this one thing, for the material (``words.piece``): no part of its shape
    share: tuple = ()                   # (close, near, light): how much of its triangles it keeps, 1 = all, so that the whole vehicle stays inside its limit (``fair``)

    def for_instance(self):
        """Bake reflected lettering through placed() before instancing it in the scene or on the page."""
        if self.kind == "sign" and self.turn[0] * self.turn[1] < 0:
            return replace(self, mirrored=True, turn=(self.turn[0], -self.turn[1]))
        return self

    @property
    def key(self) -> str:
        zone = getattr(self.module, "zone", 0)
        return f"{self.kind}{'@' if self.shelf else ''}{self.shelf}/{self.module.id}.{self.module.version}{'m' if self.mirrored else ''}{f'z{zone}' if zone else ''} {self.v.key()}{f' share {self.share}' if self.share else ''}"

    @property
    def matrix(self) -> np.ndarray:
        M = np.diag([self.turn[0], self.turn[1], 1.0, 1.0])
        M[:3, 3] = self.at
        return M


def level_of(m: Module, level: str) -> str:
    """The level a module really draws when it is asked for this one: what is the same shape is one file and one mesh."""
    level = "close" if level == FULL and not m.full else level
    return "near" if level == "close" and not m.close else level


def most_of(m: Module, budget: dict, kind: str, level: str, values: Values) -> int:
    """The most triangles of a module at a level."""
    own = (m.budget(values) if callable(m.budget) else m.budget) or budget.get(kind) or (FULL_MOST[kind],)
    return max((getattr(budget, "full", None) or FULL_MOST).get(kind, 0), own[0]) if level == FULL else own[LEVELS.index(level)]


def model_of(p: Piece, level: str, split: bool, budget: dict) -> kit.Model:
    """The module's shape in its own coordinates, thinned to its limit. ``budget`` = {kind: (close, near, light)}."""
    level = level_of(p.module, level)
    with kit.at_level("close" if level == FULL else level):
        m = p.module.make(p.v.at(level, split))
        if p.kind == "crane":                                         # (painted by itself: ``paint.numbers``' ``cr``)
            for q in m.parts:
                q.zone = 3
        for q in m.parts if getattr(p.module, "zone", 0) else ():     # (a train's body has a colour of its own beside its cabs')
            q.zone = q.zone or p.module.zone
        most = most_of(p.module, budget, p.kind, level, p.v)
        if not m.made:
            m.parts = kit.within(kit.light_only(m.parts) if level == "light" else m.parts, most)
        if p.share and level != FULL and p.share[LEVELS.index(level)] < 1:
            share = p.share[LEVELS.index(level)]
            limit = int(kit.triangles(m.parts) * share)
            if callable(budget.get("whole")):
                # Below half detail even the small repeated parts must share
                # the cut. A loaded bed can have 640 boxes of 108 faces each.
                m.parts = kit.within(m.parts, limit, least=60 if share < .5 else 150)
            else:
                from .trains._look import thinned
                m.parts = thinned(m.parts, limit, level)
    return placed(m, replace(p, at=(0.0, 0.0, 0.0), turn=(1, -1), node="body", prefix="", tag="", hinge=None)) if p.mirrored else m


def pieces_at(lay, level: str) -> list:
    """The pieces of a vehicle at a level: at "Full" some kinds have more of them (a truck's cab: what stands in it)."""
    if level == FULL and getattr(lay, "cab_fittings", None):
        from . import cab_things
        return cab_things.pieces(lay, lay.full_pieces())
    return lay.full_pieces() if level == FULL and hasattr(lay, "full_pieces") else lay.pieces()


def fair(pieces: list, count, budget: dict) -> list:
    """The same pieces, each with a little less when all of them together are over ``budget["whole"]`` (close, near, light). ``count(piece)`` = its
    triangles as {level: number}, only the levels that are made. What is inside the limit stays as it is, to the last corner."""
    whole = budget.get("whole")
    if not whole:
        return pieces
    if callable(whole):
        return whole(pieces, count)
    total = dict.fromkeys(LEVELS, 0)
    for p in pieces:
        for level, n in count(p).items():
            total[level] += n
    share = tuple(1 if total[k] <= most else int(98 * most / total[k]) / 100 for k, most in zip(LEVELS, whole))
    return pieces if min(share) == 1 else [replace(p, share=share) for p in pieces]


def swapped(name: str) -> str:
    return name[:-2] + {".L": ".R", ".R": ".L"}[name[-2:]] if name[-2:] in (".L", ".R") else name


def on(p: Piece, a, move=True) -> tuple:
    """A point (or a direction) of the module on the vehicle."""
    return tuple(float(c) * s + (t if move else 0.0) for c, s, t in zip(a, (*p.turn, 1), p.at))


def hung(p: Piece, d: kit.Door, there=()) -> kit.Door:
    """A hinge of the module on the vehicle: on the other side it opens the other way."""
    far = tuple(c * s for c, s in zip(d.far, (*p.turn, 1))) if d.how == "slide" else d.far * p.turn[0] * p.turn[1] if d.how == "z" else d.far * p.turn[0] if d.how == "y" else d.far * p.turn[1] if d.how == "x" else d.far
    return replace(d, pivot=on(p, d.pivot), far=far, on=p.prefix + d.on + p.tag if d.on in there else d.on or ("" if p.node == "body" else p.node))


def placed_lamps(lamps, p: Piece) -> list:
    flip = p.turn[0] * p.turn[1] < 0
    other = {"left": "right", "right": "left"} if flip else {}
    return [replace(q, name=swapped(q.name) if flip else q.name, at=on(p, q.at), aim=on(p, q.aim, False), function=other.get(q.function, q.function)) for q in lamps]


def placed_logo(logo, p: Piece) -> list:
    return [(s * p.turn[1], x * p.turn[0] + p.at[0], z + p.at[2], w, h, y) for s, x, z, w, h, y in logo]


def readable(q: kit.Part, about=None) -> kit.Part:
    """Letters that were mirrored, turned back about their own middle (or that of ``about``: a badge of several pieces, about its tile's)."""
    a = about or q
    n = np.cross(a.V[a.T[:, 1]] - a.V[a.T[:, 0]], a.V[a.T[:, 2]] - a.V[a.T[:, 0]])
    n = n[np.linalg.norm(n, axis=1).argmax()]                         # (its largest face: the way it looks)
    u = np.cross([0, 0, 1.0], n)
    u /= np.linalg.norm(u)
    c = (a.V.max(0) + a.V.min(0)) / 2
    return replace(q, V=q.V - 2 * ((q.V - c) @ u)[:, None] * u, N=q.N - 2 * (q.N @ u)[:, None] * u, T=q.T[:, ::-1])


def placed(m: kit.Model, p: Piece) -> kit.Model:
    """The model where the piece stands on the vehicle."""
    if isinstance(p, Posed) and not p.mirrored:                       # (a mirrored one is on its way to a shape of its own)
        return stood(m, p)
    R, t, flip = np.diag([*p.turn, 1.0]), np.array(p.at, float), p.turn[0] * p.turn[1] < 0
    out, tile = replace(m, parts=[], far=[q.moved(R, t) for q in m.far], axles=[]), None
    for q in m.parts:
        r = q.moved(R, t, node=p.node if q.node == "body" else p.prefix + q.node + p.tag)
        if flip and r.lamp:
            a, _, b = r.lamp.rpartition(":")
            r.lamp = f"{swapped(a)}:{b}"
        if flip and r.name.endswith(("SIGN LAMPS", "BUS NUMBER", "NUMBER PLATE")):     # letters stay readable on the other side
            r = readable(r)
        elif flip and r.name == "BADGE":
            tile = r if r.mat == "chrome" and (tile is None or np.linalg.norm(r.V.mean(0) - tile.V.mean(0)) > .2) else tile
            r = readable(r, tile)
        out.parts.append(r)
    out.lamps, out.logo = placed_lamps(m.lamps, p), placed_logo(m.logo, p)
    out.boxes = [(size, on(p, a)) for size, a in m.boxes]
    out.doors = {p.prefix + k + p.tag: hung(p, d, m.doors) for k, d in m.doors.items()}
    if p.hinge is not None:
        out.doors[p.node] = p.hinge
    out.steer = (on(p, m.steer[0]), on(p, m.steer[1], False)) if m.steer else ()
    return out


def renamed(have, more) -> dict:
    """{old: new} for the names of ``more`` that ``have`` has already: "side_2.L" -> "side_2_n2.L"."""
    seen, out = set(have), {}
    for n in more:
        stem, side = (n[:-2], n[-2:]) if n[-2:] in (".L", ".R") else (n, "")
        k, new = 1, n
        while new in seen:
            k += 1
            new = f"{stem}_n{k}{side}"
        seen.add(new)
        out[n] = new
    return out


def joined(pieces: list, axles: list, level: str, split: bool, budget: dict) -> kit.Model:
    """The whole vehicle as one model: for tests and tools; the scene shows its pieces (``blender/vehicles.py``)."""
    out = kit.Model([], None, axles=axles)
    first = {}

    def counted(p):
        if p.key not in first:
            first[p.key] = model_of(p, level, split, budget)
        return {level: kit.triangles(first[p.key].parts)}

    for p in fair(pieces, counted, budget) if level != FULL and budget.get("whole") else pieces:
        m = spun(first.get(p.key) or model_of(p, level, split, budget), p)
        new = renamed([q.name for q in out.lamps], [q.name for q in m.lamps])
        for q in m.parts:
            a, _, b = q.lamp.rpartition(":")
            if a:
                q.lamp = f"{new.get(a, a)}:{b}"
        out.lamps += [replace(q, name=new[q.name]) for q in m.lamps]
        out.parts += m.parts
        out.doors.update(m.doors)
        out.logo += m.logo
        out.boxes += m.boxes
        out.far += m.far
        out.skin, out.steer = out.skin or m.skin, out.steer or m.steer
    return out


def split_of(key: str, split: bool) -> int:
    """A split cab on springs (2 in task 0886) now carries its front mirror too (3)."""
    return 3 if split and key.startswith("cab") else int(split)


def piece_file(p: Piece, level: str, split: bool, code, what: str) -> str:
    h = hashlib.sha256(f"{code}|{level}|{split_of(p.key, split)}|{p.key}".encode()).hexdigest()[:16]
    return f"{what}_{p.kind}_{p.module.id}_{h}.npz"


# --------------------------------------------------------------------------------------------- room along a line
def pack(rooms: list, free: list, gap: float) -> tuple:
    """A place (its front end) for each room in the free stretches [(from, to)] front to back, the first that is long enough, in the order
    given; when that does not work, the longest first. -> (places or None, which one found none, the longest stretch it could have had)."""
    def run(order):
        left, out = [[a, b] for a, b in free], {}
        for k in order:
            hit = next((s for s in left if s[0] - s[1] >= rooms[k] - 1e-6), None)
            if hit is None:
                return None, k, max([0.0] + [s[0] - s[1] for s in left])
            out[k] = hit[0]
            hit[0] -= rooms[k] + gap
        return [out[k] for k in range(len(rooms))], -1, 0.0
    got = run(range(len(rooms)))
    if got[0] is None:
        again = run(sorted(range(len(rooms)), key=lambda k: -rooms[k]))
        return again if again[0] is not None else got
    return got


# --------------------------------------------------------------------------------------------- what fits, and what gives way
@dataclass
class Clash:
    text: str                           # one sentence, as the user reads it
    fields: tuple                       # the choices it is about: these may give way
    entry: Optional[tuple] = None       # (field, number in its list) of a thing that found no place


def small(text: str) -> str:
    """As it stands within a sentence: "AdBlue tank" and "LED lamps" keep their capitals."""
    word = text.partition(" ")[0]
    return text if word[1:] != word[1:].lower() or text[:1].isdigit() else text[:1].lower() + text[1:]


def strange(f, v) -> str:
    """What of a value its field does not know, as the user reads it."""
    if f.id == "cab_plates":
        from .cab_things_list import _plates
        return _plates.problem(v)
    if f.sort == "several" and isinstance(v, (list, tuple)):
        v = ", ".join((o.label + " with a choice of its own" if (o := f.option(e[0])) else e[0]) if (e := entry(x)) else str(x) for x in v if not f.takes([x])) or f"{len(v)} things"
    return str(v)[:60]


def many_of(label: str) -> bool:
    """Is this one thing or several, for the verb: "Shelves need", "Row of seats needs"."""
    head = label.split(" of ")[0].split(" with ")[0].split(" on ")[0]
    return head.endswith("s") and not head.endswith("ss")


def does(label: str, one: str, several: str) -> str:
    return f"{label} {several if many_of(label) else one}"


def shown(f, v) -> str:
    """A value in words: "2.9 m", "steel box", "fuel tank and tool box"."""
    if f.sort == "number":
        return f"{v:g} {f.unit}".strip()
    if f.sort == "text":
        return f"'{v}'" if v else "nothing"
    names = {o.id: small(o.label) for o in f.options}
    if f.sort == "several":
        return " and ".join(names.get((entry(e) or ("",))[0], "?") for e in v) or "nothing"
    return names.get(v, str(v))


class Frame:
    """The answers for vehicles put together from modules. A kind of vehicle says ``fields(sp)``, ``work_out(sp)`` (an object with ``clashes``,
    ``value(name)``, ``pieces()``, ``axle_list()``, ``size()``, ``coupling()``), ``title(sp)`` and the four lists below."""
    shelf: Shelf = None
    sprays = True                       # its wheels throw the road's dirt up
    words = SP                          # whose texts of choices these are: ``core/boats`` has its own ``spec``
    noun = "vehicle"
    full = False                        # True: it has more to show at "Full"
    limits: tuple = ({}, {})            # triangles per ``Piece.kind``: {kind: (close, near, light)}, {kind: far}
    order: tuple = ()                   # the choices in the order in which they give way; what is not named goes first
    size_fields: tuple = ()             # what may give way when the vehicle is larger than the law allows
    lead: tuple = ()                    # what is chosen first at random, the rest round it
    keep_long: tuple = ("axles", "wheelbase", "body")               # what stays as long as it can when everything else goes back to the usual
    tells: tuple = ()                   # what is always said when it changes with something else
    prefixes: tuple = ()                # ("body", "crane"): their own choices come and go with them ("body_length")

    def __init__(self):
        self._kept = {}

    # ---- to be said by the kind of vehicle
    def fields(self, sp) -> tuple:
        raise NotImplementedError

    def work_out(self, sp):
        raise NotImplementedError

    def title(self, sp) -> str:
        raise NotImplementedError

    def unlike(self, sp, name, a, b) -> float:
        """How different two options are: the nearest one is tried first."""
        return 0.0

    # ---- what follows from it
    def forget(self):
        self._kept.clear()

    def layout(self, sp):
        """The vehicle worked out; the last ones are kept."""
        key = json.dumps({k: v for k, v in sp.items() if k not in ("paint", "dirt", "state", "seed", "plate", "made", "fmt")}, sort_keys=True, default=str)
        got = self._kept.get(key)
        if got is None:
            if len(self._kept) > 500:
                self._kept.clear()
            got = self.work_out(copy.deepcopy(sp))
            if self.full and sp.get("kind") == "truck":
                from . import cab_things
                cab_things.prepare(got)
            self._kept[key] = got
        return got

    def field(self, sp, name):
        return next((f for f in self.fields(sp) if f.id == name), None)

    def value(self, sp, name):
        if name in ("cab_items", "cab_plates") and self.full and self.field(sp, name):
            return copy.deepcopy(self.layout(sp).listed(name))
        return copy.deepcopy(self.layout(sp).value(name))             # (the layout is kept for every vehicle that is the same)

    def faults(self, sp) -> list:
        """Every clash, and where it is larger than the law allows."""
        return [*self.layout(sp).clashes, *(Clash(t, ("trailer", *self.size_fields)) for t in self.words.legal(sp))]

    def problems(self, sp) -> list:
        return [c.text for c in self.layout(sp).clashes]

    def read(self, sp) -> dict:
        """Every choice has a value: what a text does not say is as on a new one."""
        out = dict(sp)
        for f in self.fields(out):
            if out.get(f.id) is None:
                out[f.id] = first(f)
        return out

    def version(self, sp):
        """1, or which modules are newer than their first shape: "body/box.2 cab/long_round.3"."""
        got = sorted({f"{p.module.role}/{p.module.id.partition('-')[0]}.{p.module.version}" for p in self.layout(sp).pieces() if p.module.version > 1})
        return " ".join(got) or 1

    def why_not(self, sp, name, option) -> str:
        """The first thing in the way of this choice beside the others as they are; "" = nothing. In a ``Several``: of one more."""
        if name == "design":
            return next((c.text for c in self.faults(self.with_design(sp, option, ()))), "")
        f = self.field(sp, name)
        if f is None:
            return f"This {self.noun} does not have that choice"
        if f.sort == "several" and entry(option) is not None:
            option = [*self.layout(sp).listed(name), option]
        if not f.takes(option):
            return f"{f.label}: {f.why(option)}" if f.sort == "text" else f"{f.label}: {f.range()}" if f.sort == "number" else f"{f.label}: at most {f.most}" if f.sort == "several" and isinstance(option, list) and len(option) > f.most \
                else "This vehicle does not have that choice"
        old = {c.text for c in self.faults(sp)}
        return next((c.text for c in self.faults(self.settle({**sp, name: option}, sp)) if c.text not in old), "")

    def with_design(self, sp, design_id, chosen) -> dict:
        """The vehicle with another design: what was not chosen by hand is as that one usually has it."""
        out = {n: v for n, v in sp.items() if n in self.words._COMMON}
        out["design"] = design_id
        was = {f.id: f for f in self.fields(sp)} if self.words._framed(sp) is self else {}
        for _round in range(2):                                       # (a second time: a body brings choices of its own)
            for f in self.fields(out):
                v = sp.get(f.id)
                mine = f.id in chosen or f.id in was and v != first(was[f.id])
                out[f.id] = v if mine and f.takes(v) else first(f)
        own = {f.id for f in self.fields(out)}                        # (what the first round's body had and this one has not goes)
        return {n: v for n, v in out.items() if n in own or n == "design" or n in self.words._COMMON}

    def settle(self, sp, before) -> dict:
        """The choices that came or went with a body or a crane: a new one gets its first value, one that is not there any more goes, one that
        both have stays."""
        now = self.fields(sp)
        names = {f.id for f in now}
        gone = {f.id for f in self.fields(before)} - names if self.words._framed(before) is self else set()
        out = {k: v for k, v in sp.items() if k not in gone}
        moved = [p for p in self.prefixes if sp.get(p) != before.get(p)]
        for f in now:
            v = out.get(f.id)
            if v is None or f.id.partition("_")[0] in moved and not f.takes(v) and v == before.get(f.id):
                out[f.id] = first(f)
        return out

    def change(self, sp, choices) -> tuple:
        """(the vehicle with these choices, what gave way in sentences). What was chosen now stays."""
        k = self.words.get(sp["kind"])
        other = choices.get("design", sp.get("design")) != sp.get("design")
        if other:
            t = {**self.with_design({**sp, **choices, "design": sp.get("design")}, choices["design"], choices)}
        else:
            t = {**sp, **choices}
        t = self.settle(t, sp)
        lost = self._lost(sp, t, choices, other) if self.words._framed(sp) is self else []
        for n, v in choices.items():
            f = self.field(t, n)
            if f is None and n not in self.words._FREE:
                raise ValueError(f"{k.title} has no choice '{n}'")
            if f is not None and not f.takes(v):
                raise ValueError(f"{f.label}: {f.why(v)}" if f.sort == "text" else f"{f.label}: {f.range()}" if f.sort == "number" else f"{k.title}: {f.label}: '{strange(f, v)}' is not known")
            if f is not None and v is not None:
                t[n] = f.tidy(v) if f.sort == "text" else v
        if not set(choices) - {"paint", "dirt", "state", "seed", "plate", "made"}:
            return t, lost
        fresh = {}
        for n in choices:                                             # in a list: what is new in it stays, the rest may go
            f = self.field(t, n)
            if f is not None and f.sort == "several" and choices[n] is not None:
                was = [json.dumps(entry(w)) for w in (self.layout(sp).listed(n) if self.words._framed(sp) is self and self.field(sp, n) else ())]
                now = [json.dumps(entry(e)) for e in choices[n]]
                fresh[n] = [e for e in now if e not in was] or now
        got, said = self.give_way(t, set(choices), fresh)
        said = [*lost, *said]
        return got, [*said, *self._unsaid(sp, got, choices, said, other)]

    def _unsaid(self, sp, got, choices, said, other) -> list:
        """What went or came with something else and no sentence names yet: every choice made by hand, and a permit."""
        if self.words._framed(sp) is not self:
            return []
        out, now = [], {f.id: f for f in self.fields(got)}
        for f in self.fields(sp):
            a, b, g = sp.get(f.id), got.get(f.id), now.get(f.id)
            if f.id in choices or a == b or a is None or not f.takes(a) or any(q.startswith((f.label + ":", f.label + " follows")) for q in said):
                continue
            mine = a != first(f)
            if f.sort == "one" and g is not None and b is not None and (mine and not other or f.id in self.tells):
                u, w = shown(f, a), shown(g, b)
                if u != w:
                    out.append(f"{f.label}: {w} instead of {u}")
            elif mine and not other and f.sort == "one" and g is None and not (f.id.partition("_")[0] in self.prefixes and f.id not in self.prefixes):
                out.append(f"{f.label}: this one has no such choice")
            elif mine and not other and f.sort == "text":
                out.append(f"{f.label}: {shown(f, a)} is not there any more")
            elif mine and not other and f.sort == "number":
                out.append(f"{f.label} follows the rest again" if g is not None else f"{f.label}: {shown(f, a)} is not there any more")
            elif mine and not other and f.sort == "several" and not any(q.partition(" went")[0] in [o.label for o in f.options] for q in said if " went" in q):
                out.append(f"{f.label}: what it usually has instead of {shown(f, a)}")
        return out

    def _lost(self, sp, t, choices, other) -> list:
        """What was chosen by hand and is not there any more with this body, crane or design: a sentence each."""
        out = []
        for f in self.fields(sp):
            v = sp.get(f.id)
            if f.id in choices or v is None or v == first(f) or not f.takes(v) or t.get(f.id) == v:
                continue
            part = f.id.partition("_")[0]
            old = self.field(sp, part) if part in self.prefixes and f.id != part else None
            no = "do not go" if f.sort == "one" and many_of(shown(f, v)) else "does not go"
            went = f"went with the {shown(old, sp[part])}" if old is not None and self.field(t, f.id) is None else \
                f"{no} with the {shown(old, t[part])}" if old is not None and t.get(part) != sp.get(part) else f"{no} with this one" if other else "is not kept"
            out.append(f"{f.label}: {shown(f, v)} {went}")
        return out

    def drawn(self, sp, split: bool = False):
        """The layout its shapes are drawn from: in parts (``split``) everything that ``Kind.pose`` moves is at rest."""
        return self.layout(sp)

    def stays(self, keep) -> tuple:
        """Choices that never give way to these: who picks a tyre does not get another vehicle."""
        return ()

    def _order(self, sp) -> list:
        own = [f.id for f in self.fields(sp) if f.id not in self.order]
        return ["trailer", *own, *self.order]

    def _ways(self, sp, name, why, keep, fresh) -> list:
        """What this choice could be instead: [(value, sentence)]."""
        f = self.field(sp, name)
        if name == "trailer":
            return [(None, f"The trailer went: {small(why)}")] if sp.get("trailer") is not None and name not in keep else []
        if f is None:
            return []
        v, out = sp.get(name), []
        if v is not None and not f.takes(v):                          # (a word of a newer app, or a broken text)
            return [([e for e in v if f.takes([e])][:f.most] if f.sort == "several" and isinstance(v, (list, tuple)) else first(f), why)]
        if f.sort == "several":
            now = [entry(e) for e in v or ()]
            free = [k for k in range(len(now) - 1, -1, -1) if json.dumps(now[k]) not in fresh.get(name, () if name not in keep else [json.dumps(e) for e in now])]
            for k in free:
                i, own = now[k]
                m = self.shelf.get("thing", i)
                grow = getattr(m, "grow", "")
                if grow and own.get(grow) is not None:
                    less = {n: x for n, x in own.items() if n != grow}
                    unit = next(g.unit for g in m.fields if g.id == grow)
                    out.append(([*v[:k], [i, less] if less else i, *v[k + 1:]], f"{m.label}: not {own[grow]:g} {unit} any more: {small(why)}"))
            for k in free:
                m = self.shelf.get("thing", now[k][0])
                out.append(([*v[:k], *v[k + 1:]], f"{m.label if m else now[k][0]} went: {small(why)}"))
            return out
        if name in keep or f.sort == "text":                          # (words are in nobody's way)
            return []
        if f.sort == "number":
            return [(None, f"{f.label} follows the rest again: {small(why)}")] if v is not None else []
        ids, label = f.ids(), {o.id: o.label for o in f.options}
        at = ids.index(v) if v in ids else 0
        for i in sorted((i for i in ids if i != v), key=lambda i: (self.unlike(sp, name, v, i), abs(ids.index(i) - at))):
            out.append((i, f"{f.label}: {small(label[i])} instead of {small(label.get(v, str(v)))}: {small(why)}"))
        return out

    def _with(self, sp, name, v) -> dict:
        if name == "trailer":
            return {k: x for k, x in sp.items() if k != "trailer"}
        return self.settle({**sp, name: v}, sp)

    def give_way(self, sp, keep, fresh=None) -> tuple:
        """The other choices give way until nothing is in the way of ``keep``: one at a time, the least important first; when that is not
        enough, everything else is as this design usually has it."""
        said, fresh, start = [], fresh or {}, sp
        chosen = set(keep)
        keep = {*keep, *(n for n in self.stays(keep) if sp.get(n) is not None)}
        while len(said) < 40:
            bad = self.faults(sp)
            if not bad:
                return sp, said
            step = self._step(sp, bad, keep, fresh)
            if step is None:
                break
            sp = step[0]
            said.append(step[1])
        left = [*self.faults(sp), *self.faults(start)]                # what is said is about what was chosen, not about a way that was tried
        why = next((c for c in left if chosen & set(c.fields)), left[0]).text
        for first_ones in ((), self.keep_long):
            t = start
            for n in self._order(start):
                f = self.field(t, n)
                if n == "trailer" and n not in keep:
                    t = self._with(t, n, None)
                elif f is not None and n not in keep and t.get(n) != first(f) and n not in first_ones and not getattr(f, "whole", False):
                    u = self._with(t, n, first(f))
                    t = u if all(u.get(q) == t.get(q) for q in keep) else t
            more = []
            while len(more) < 12:
                bad = self.faults(t)
                if not bad:
                    return t, [f"The other choices are as this {self.noun} usually has them: {small(why)}", *more]
                step = self._step(t, bad, keep, fresh)
                if step is None:
                    break
                t = step[0]
                more.append(step[1])
        raise ValueError(why)

    def _step(self, sp, bad, keep, fresh):
        """One choice that gives way and leaves fewer clashes than there were."""
        def whole(n):
            return getattr(self.field(sp, n), "whole", False)

        def heavy(xs, t):                                              # (those that single things of a whole list cannot settle, one after the other)
            return sum(not x.fields or not all(whole(q) and q not in keep and self.field(sp, q).takes(t.get(q)) for q in x.fields) for x in xs)
        for count in (lambda xs, t: len(xs), heavy):
            for c in bad[:3]:
                for n in self._order(sp):
                    if n not in c.fields:
                        continue
                    alike = sum(x.text == c.text for x in bad) if whole(n) else 1      # two things can be in the way for the same reason
                    for v, text in self._ways(sp, n, c.text, keep, fresh):
                        t = self._with(sp, n, v)
                        if any(t.get(q) != sp.get(q) for q in keep):   # (another body, and the length just chosen would be gone)
                            continue
                        left = self.faults(t)
                        if count(left, t) < count(bad, sp) and sum(x.text == c.text for x in left) < alike:
                            return t, text
            if not any(whole(f.id) and sp.get(f.id) for f in self.fields(sp)):
                break
        return None

    def random(self, sp, seed: int, held) -> dict:
        """The vehicle of this number: each choice drawn among those that fit, ``lead`` first; what is held stays."""
        t = self.read(sp)
        keep = set()
        names = [*self.lead, *(f.id for f in self.fields(t) if f.id not in self.lead)]
        for i in names:
            f = self.field(t, i)
            if f is None:
                continue
            h = held(i)
            if f.sort == "one":
                ok = [(o.id, o.weight or (1e-6 if h else 0)) for o in f.options if (o.weight > 0 if h is None else o.id in h)]
                if not ok and h is not None:
                    raise ValueError(f"No {self.noun} fits what is held")
                got = self.words.pick(seed, i, ok)
                while got is not None and h is None and self.why_not(t, i, got):        # the same as drawing among those that fit, without asking for all
                    ok = [q for q in ok if q[0] != got]
                    got = self.words.pick(seed, i, ok)
                t = self._with(t, i, got or t[i])
            elif h is not None:
                t = {**t, i: list(h) if f.sort == "several" else h[0]}
                if not f.takes(t[i]):
                    raise ValueError(f"No {self.noun} fits what is held")
            if h is not None:
                keep.add(i)
        return self.give_way(t, keep)[0]


# --------------------------------------------------------------------------------------------- shapes that stand turned (task 0889a)
@dataclass
class Turned(Piece):
    """A piece turned about the upright axis through ``at``: a wheel pair that steers. ``spin`` = radians to the left. What moves inside it
    (``kit.Model.doors``: "arm") is called after its own node on the vehicle, "pair_3L.arm", because there are many of it."""
    spin: float = 0.0

    @property
    def matrix(self) -> np.ndarray:
        c, s = np.cos(self.spin), np.sin(self.spin)
        M = np.eye(4)
        M[:3, :3] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.diag([*self.turn, 1.0])
        M[:3, 3] = self.at
        return M

    @property
    def rot(self) -> tuple:
        """The turn, row by row, as ``Posed`` says it; () = straight."""
        c, s = float(np.cos(self.spin)), float(np.sin(self.spin))
        return (c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0) if self.spin else ()

    def inner(self, name: str) -> str:
        return self.node if name in ("", "itself") else f"{self.node}.{name}"


def inner_name(p: Piece, name: str) -> str:
    """What a moving part of a piece is called on the vehicle."""
    return p.inner(name) if name and isinstance(p, Turned) and p.node != "body" else name


def inner_on(p: Piece, name: str, on_: str) -> str:
    """What a moving part of a piece goes along with: another one of the same piece, or the piece; the piece itself (the door "itself") with the body."""
    if inner_name(p, name) == name:
        return on_
    return "body" if name == "itself" else inner_name(p, on_) if on_ else p.node


def spun(m: kit.Model, p: Piece) -> kit.Model:
    """``placed`` for every piece, also a turned one."""
    out = placed(m, p)
    if not isinstance(p, Turned):
        return out
    c, s = np.cos(p.spin), np.sin(p.spin)
    R, at = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]), np.array(p.at, float)
    out.parts = [q.moved(R, at - R @ at) if p.spin else q for q in out.parts]
    for q, o in zip(out.parts, m.parts):
        q.node = p.node if o.node == "body" else inner_name(p, o.node)
    out.doors = {inner_name(p, k): replace(d, pivot=tuple((R @ (np.array(on(p, d.pivot)) - at) + at).tolist()), on=inner_on(p, k, d.on)) for k, d in m.doors.items()}
    out.lamps = [replace(q, at=tuple((R @ (np.array(q.at) - at) + at).tolist()), aim=tuple((R @ np.array(q.aim)).tolist())) for q in out.lamps] if p.spin else out.lamps
    return out


# --------------------------------------------------------------------------------------------- shapes on something that moves (task 0891a)
@dataclass
class Posed(Piece):
    """A piece turned any way: a boom's section, a cylinder's rod. ``at`` + ``rot`` (a turn, row by row) = where it stands now, ``rest_at`` = where it
    stands with every joint at zero (the dirt is worked out from there), ``pivot`` = the hinge of its ``node``, at zero too."""
    rot: tuple = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    rest_at: tuple = (0.0, 0.0, 0.0)
    pivot: tuple = (0.0, 0.0, 0.0)

    @property
    def R(self) -> np.ndarray:
        """The turn with the sides swapped as ``turn`` says."""
        return np.array(self.rot, float).reshape(3, 3) @ np.diag([*self.turn, 1.0])

    @property
    def matrix(self) -> np.ndarray:
        M = np.eye(4)
        M[:3, :3], M[:3, 3] = self.R, self.at
        return M

    def point(self, a, move=True) -> tuple:
        """A point (or a direction) of the module on the vehicle."""
        return tuple((self.R @ np.array(a, float) + (np.array(self.at, float) if move else 0.0)).tolist())


def stood_lamps(lamps, p: Posed) -> list:
    """``placed_lamps`` for a piece turned any way."""
    flip = p.turn[0] * p.turn[1] < 0
    other = {"left": "right", "right": "left"} if flip else {}
    return [replace(q, name=swapped(q.name) if flip else q.name, at=p.point(q.at), aim=p.point(q.aim, False), function=other.get(q.function, q.function)) for q in lamps]


def stood(m: kit.Model, p: Posed) -> kit.Model:
    """``placed`` for a piece turned any way."""
    t, flip = np.array(p.at, float), p.turn[0] * p.turn[1] < 0
    boxes = [kit.rbox("BOX", "body", size, a, 0, 0) for size, a in m.boxes]                # (a turned box is no box any more: it goes along as a shape)
    out = replace(m, parts=[], far=[q.moved(p.R, t) for q in [*m.far, *boxes]], axles=[], logo=[], boxes=[])
    for q in m.parts:
        r = q.moved(p.R, t, node=p.node if q.node == "body" else q.node)
        if flip and r.lamp:
            a, _, b = r.lamp.rpartition(":")
            r.lamp = f"{swapped(a)}:{b}"
        out.parts.append(r)
    out.lamps = stood_lamps(m.lamps, p)
    out.doors = {k: replace(d, pivot=p.point(d.pivot), on=d.on or p.node) for k, d in m.doors.items()}
    out.steer = (p.point(m.steer[0]), p.point(m.steer[1], False)) if m.steer else ()
    return out
