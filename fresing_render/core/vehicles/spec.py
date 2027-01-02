"""A vehicle as one small text of choices (task 0836b; no Blender).

A **kind** (``Kind``: van, truck, …) lists its **fields** (cab, body, doors …) and what does not go together (``Rule``). A **design**
(``Design``) is the whole look of one vehicle of a kind: it makes the shape, and says which of the kind's choices it is made with. A
**spec** is a plain dict with the kind, the design, one choice per field, plus paint, dirt, lamps' state, plate and seed;
``write`` / ``read`` turn it into the text a project stores. Whoever shows choices asks ``options(sp, field)``: only what
fits is in it. Everything the app does not know (a newer app's words) is kept as it is.

**Four sorts of field** (tasks 0883a, 0888b): ``Field`` = one of a list, ``Number`` = metres, litres, tonnes from … to (None = automatic: it follows
the other choices), ``Several`` = any of a list, also more than once, each with choices of its own (None = the usual ones), ``Text`` = words he types (None = automatic). Which fields a vehicle
has may depend on its choices: ask ``fields(sp)``, never ``kind.fields``. A design with a ``frame`` is put together from modules
(``truck_frame.py``): that object then answers what fits.

``random_spec(seed, hold)``: the same seed gives the same vehicle. Every choice draws its own number from the seed, so holding
one choice – or a later version that offers more – leaves the others as they were wherever that is possible.
"""
from __future__ import annotations

import hashlib
import copy
import json
import math
from dataclasses import dataclass, field
from functools import cached_property
from typing import Callable, Optional

FORMAT = 1
GROUPS = {"van": "Vans", "truck": "Trucks", "bus": "Buses", "trailer": "Trailers", "car": "Cars", "machine": "Machines on wheels", "rail": "Trains"}
STATES = ("AUTO", "OFF", "PARKED", "DRIVING", "BRAKING", "TURN_LEFT", "TURN_RIGHT", "HAZARD", "WORKING", "REVERSING")

# Directive 96/53/EC, Annex I (weights and sizes in the EU), read on 23 Dec 2026 in the version of 31 Dec 2020:
# https://www.legislation.gov.uk/eudr/1996/53/annex/I – 1.1 lengths, 1.2 width, 1.3 height, 1.6 king pin to the rear, 1.8 the
# loading areas of a road train
LEGAL = {"length": 12.00, "articulated": 16.50, "road_train": 18.75, "width": 2.55, "conditioned": 2.60, "height": 4.00,
         "king_pin": 12.00}
LEGAL_SOURCE = "https://www.legislation.gov.uk/eudr/1996/53/annex/I"
# the long Dutch combinations (LZV): whole length, tonnes, vehicles at most. From a search's extracts of the RDW's page and the Staatscourant on 25 Dec 2026
# (neither page could be opened): https://www.rdw.nl/en/exceptional-transport/requesting-an-exemption-for-lzv-ecocombi and
# https://zoek.officielebekendmakingen.nl/stcrt-2012-26634.pdf
LONG = {"length": 25.25, "weight": 60.0, "vehicles": 3}


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    weight: float = 1.0                 # how often it is seen; 0 = never at random
    fields: tuple = ()                  # in a ``Several``: what can be chosen of this one (a tank's litres)


@dataclass(frozen=True)
class Field:
    """One choice of a kind. The first option is what a new vehicle has. ``shape`` False: it changes no mesh."""
    id: str
    label: str
    options: tuple
    shape: bool = True
    group: str = ""                     # its heading on the page
    sort = "one"

    @cached_property
    def _ids(self) -> tuple:
        # A frozen field is shared by many candidate layouts. Replacing its options makes a fresh field.
        return tuple(o.id for o in self.options)

    def ids(self) -> tuple:
        return self._ids

    def takes(self, v) -> bool:
        return isinstance(v, str) and v in self.ids()


@dataclass(frozen=True)
class Number:
    """A size with a range and a step. None = automatic: ``value(sp, id)`` says what it is then."""
    id: str
    label: str
    lo: float
    hi: float
    step: float = .05
    unit: str = "m"
    shape: bool = True
    group: str = ""
    fine: bool = False                  # any value between the steps too (an arm's angle); else a step of 1 or more means whole numbers (axles)
    sort = "number"

    def takes(self, v) -> bool:
        return v is None or isinstance(v, (int, float)) and not isinstance(v, bool) and self.lo - 1e-6 <= v <= self.hi + 1e-6 and (self.fine or self.step < 1 or abs(v - round(v)) < 1e-6)

    def range(self) -> str:
        """From where to where it goes, in words."""
        return f"from {self.lo:g} to {self.hi:g} {self.unit}".strip()

    def on_step(self, v: float, how=round) -> float:
        """The nearest value there is (``how`` = math.floor: the next one down)."""
        n = how((min(self.hi, max(self.lo, v)) - self.lo) / self.step + (1e-6 if how is math.floor else 0))
        return round(min(self.hi, self.lo + n * self.step), 4)


@dataclass(frozen=True)
class Text:
    """Something the user types: a number, a name, where a bus goes. None = automatic (``words.automatic`` on a train, ``value(sp, id)`` on a bus).
    Two rules for what may be typed, each kind of vehicle names its own: ``signs`` = those the material can write, small letters and spaces are taken
    too (trains, ``words.py``); ``letters`` = exactly these (a bus: each has a shape of its own). Neither = any."""
    id: str
    label: str
    most: int = 20
    group: str = ""
    signs: str = ""
    shape: bool = False                 # True: another text is another shape (the lamps of a bus's sign)
    options: tuple = ()
    letters: str = ""
    blank: bool = False                 # "" is a choice of its own: nothing stands there; else an empty field = automatic
    sort = "text"

    def ids(self) -> tuple:
        return ()

    def takes(self, v) -> bool:
        return v is None or isinstance(v, str) and len(v.upper() if self.signs else v) <= self.most and v.isprintable() and not self._strange(v)

    def _strange(self, v: str) -> str:
        """The first one of it that cannot be written there."""
        return next((c for c in v if self.letters and c not in self.letters or self.signs and c != " " and set(c.upper()) - set(self.signs)), "")

    def range(self) -> str:
        """What it may be, in words."""
        return f"at most {self.most} " + ("letters and digits, and - . / & + ' ( ) :" if self.signs else "letters")

    def why(self, v) -> str:
        """Why these words cannot stand there; "" = they can."""
        if self.takes(v):
            return ""
        if self.signs and isinstance(v, str) and len(v) <= self.most < len(v.upper()):
            return f"at most {self.most} signs in capitals"
        c = self._strange(v) if isinstance(v, str) and len(v) <= self.most and v.isprintable() else ""
        return f"the sign \"{c}\" cannot be written there; {self.range()}" if c else self.range() + ("" if not isinstance(v, str) or v.isprintable() else ", in one line")

    def tidy(self, v):
        """As it is kept: no spaces round it; nothing typed = automatic, or nothing where that is a choice (``blank``)."""
        return None if v is None else " ".join(str(v).split()) or ("" if self.blank else None)


@dataclass(frozen=True)
class Several:
    """Any of a list, also more than once: ``["toolbox", ["tank", {"litres": 600}]]``, in the order they were chosen. None = the usual ones."""
    id: str
    label: str
    options: tuple
    shape: bool = True
    group: str = ""
    most: int = 12
    whole: bool = False                 # what is said together stays together: none of it gives way to another one of it (``body_places.py``)
    sort = "several"

    def ids(self) -> tuple:
        return tuple(o.id for o in self.options)

    def option(self, i: str) -> Optional[Option]:
        return next((o for o in self.options if o.id == i), None)

    def takes(self, v) -> bool:
        if v is None:
            return True
        if not isinstance(v, (list, tuple)) or len(v) > self.most:
            return False
        for e in v:
            got = entry(e)
            o = self.option(got[0]) if got else None
            if o is None or any(next((not f.takes(x) for f in o.fields if f.id == n), True) for n, x in got[1].items()):
                return False
        return True


def entry(e) -> Optional[tuple]:
    """One of a ``Several`` as (id, {its own choices}); None when it is no such thing."""
    if isinstance(e, str):
        return e, {}
    if isinstance(e, (list, tuple)) and 1 <= len(e) <= 2 and isinstance(e[0], str) and (len(e) == 1 or isinstance(e[1], dict)):
        return e[0], dict(e[1]) if len(e) == 2 else {}
    return None


@dataclass(frozen=True)
class Rule:
    """Two sets of choices that do not go together, and why: ``Rule({"body": "tipper"}, {"extra": "tail_lift"}, "A tipper …")``.
    A value may be a tuple of ids. A vehicle without one of the fields is not touched by the rule."""
    a: dict
    b: dict
    why: str

    def broken(self, sp: dict) -> bool:
        return _match(self.a, sp) and _match(self.b, sp)


# what holds for every kind that has these fields (0836c – f name their options like this)
RULES = (
    Rule({"body": "tipper"}, {"extra": "tail_lift"}, "A tipper has no tail lift: its body tips over the rear"),
    Rule({"body": ("tractor", "tank", "mixer", "hook_lift")}, {"extra": "tail_lift"}, "A tail lift needs a loading floor at the rear"),
    Rule({"crane": "rear"}, {"extra": "tail_lift"}, "A crane at the rear stands where the tail lift is"),
    Rule({"crane": ("behind_cab", "rear")}, {"body": ("box", "curtain", "reefer", "tank", "mixer")}, "A loader crane needs an open bed"),
    Rule({"crane": "rear"}, {"body": ("tractor", "tipper", "hook_lift")}, "A crane at the rear needs a flat bed in front of it"),
    Rule({"crane": "behind_cab"}, {"cab": ("sleeper", "high")}, "Behind a sleeper cab there is no room for a crane"),
)


@dataclass(frozen=True)
class Size:
    """Metres over all, without mirrors: from ``rear`` to ``front`` (x, the front axle at 0)."""
    rear: float
    front: float
    width: float
    height: float
    conditioned: bool = False           # a refrigerated body may be 2.60 m wide
    special: bool = False               # for loads that cannot be divided: on the road with a permit, wider or longer than Directive 96/53/EC allows
    long: bool = False                  # goes in a long combination, up to 25.25 m (``LONG``)
    longer: float = 0.0                 # metres a long aerodynamic nose may be over the law's length (Directive 96/53/EC, article 9a, since 1 Sep 2020)

    @property
    def length(self) -> float:
        return self.front - self.rear


@dataclass(frozen=True)
class Kind:
    id: str
    title: str
    group: str
    fields: tuple
    weight: float = 1.0                 # how often it is seen; 0 = never at random
    rules: tuple = ()
    # what a design may say otherwise for itself:
    zones: Callable = lambda sp: False  # has a body of its own behind the cab (paint "cab in one, body in another")
    waist: Callable = lambda sp: 1.0    # the height of a two-colour line
    couplings: Callable = lambda sp: {}     # what it can pull: {"fifth_wheel" | "drawbar" | "ball": (x, y, z)}
    hitch: Optional[Callable] = None    # a trailer: hitch(sp) -> (type, (x, y, z) of its king pin or eye)
    plates: bool = True
    pose: Callable = lambda sp: {}      # where its choices put the parts that move: {part: share 0 … 1 of its ``kit.Door``}; not named = at rest

    def field(self, name: str) -> Optional[Field]:
        return next((f for f in self.fields if f.id == name), None)


@dataclass(frozen=True)
class Design:
    """The whole look of one vehicle: proportions, face, windows, lamps, wheels. Cab length, body, paint, doors and dirt are choices
    within it."""
    id: str                             # its file's name; never changes: saved projects name it
    title: str
    kind: str
    size: Callable                      # size(sp) -> Size
    make: Callable                      # make(sp, level, split) -> kit.Model
    version: int = 1                    # raise it when the shape gets better: vehicles that stand somewhere keep the old one
    weight: float = 1.0                 # how often it is seen among its kind's designs
    offered: bool = True                # False: a draft or an old one – never shown, never at random, still made when asked for by id
    only: dict = field(default_factory=dict)    # {"cab": ("day", "sleeper")}: the choices it is made with, the first = what a new one has
    rules: tuple = ()                   # what does not go together in this design
    colour: str = "RAL 9010"            # one that suits it: its picture, the choice sheet
    about: str = ""                     # one line on what it is, for who chooses
    zones: Optional[Callable] = None    # these four: None = as its kind says
    waist: Optional[Callable] = None
    couplings: Optional[Callable] = None
    hitch: Optional[Callable] = None
    fields: Optional[tuple] = None      # its own choices instead of its kind's
    frame: Optional[object] = None      # put together from modules: this answers what there is and what fits (truck_frame.Frame)
    pose: Optional[Callable] = None     # as ``Kind.pose``; None = as its kind says


_KINDS: dict = {}
_DESIGNS: dict = {}


def register(kind: Kind) -> Kind:
    """Add a kind; a used id is refused."""
    if kind.id in _KINDS:
        raise ValueError(f"vehicle kind '{kind.id}' is there already")
    if kind.group not in GROUPS:
        raise ValueError(f"vehicle kind '{kind.id}': no group '{kind.group}'")
    taken = {"kind", "design", "made", "fmt", "paint", "dirt", "state", "plate", "seed", "trailer", "group", "colours", "scheme"}
    for f in kind.fields:
        if f.id in taken or not f.options or len(set(f.ids())) != len(f.options):
            raise ValueError(f"vehicle kind '{kind.id}': the field '{f.id}' cannot be used like this")
    _KINDS[kind.id] = kind
    return kind


def unregister(kind_id: str) -> None:
    """Take a kind with its designs out again (tests)."""
    _KINDS.pop(kind_id, None)
    for d in [d.id for d in _DESIGNS.values() if d.kind == kind_id]:
        _DESIGNS.pop(d)


def register_design(d: Design) -> Design:
    """Add a design; a used id, an unknown kind or a choice its kind does not have is refused."""
    if d.id in _DESIGNS:
        raise ValueError(f"vehicle design '{d.id}' is there already")
    k = _KINDS.get(d.kind)
    if k is None:
        raise ValueError(f"vehicle design '{d.id}': no kind '{d.kind}'")
    for n, ids in d.only.items():
        f = k.field(n)
        if f is None or not ids or isinstance(ids, str) or set(ids) - set(f.ids()):
            raise ValueError(f"vehicle design '{d.id}': its kind has no choice {n} = {ids}")
    _DESIGNS[d.id] = d
    return d


def unregister_design(design_id: str) -> None:
    """Take a design out again (tests)."""
    _DESIGNS.pop(design_id, None)


def design(design_id: str) -> Optional[Design]:
    return _DESIGNS.get(design_id)


def designs_of(kind: str = "", offered: bool = True) -> list:
    """The designs to choose from, the most common first. ``offered`` False: drafts and old ones too."""
    return sorted((d for d in _DESIGNS.values() if (not kind or d.kind == kind) and (d.offered or not offered)), key=lambda d: (-d.weight, d.id))


def design_of(sp: dict) -> Optional[Design]:
    """The vehicle's design; None when this app does not know it."""
    i = sp.get("design")
    d = _DESIGNS.get(i) if isinstance(i, str) else None
    return d if d is not None and d.kind == sp.get("kind") else None


def _usual(kind: str) -> str:
    """The design a new vehicle of this kind has: the most common one offered, else a draft."""
    got = designs_of(kind) or designs_of(kind, offered=False)
    if not got:
        raise ValueError(f"The vehicle kind '{kind}' has no design")
    return got[0].id


def trait(sp: dict, name: str):
    """``zones``, ``waist``, ``couplings`` or ``hitch`` of this vehicle: the design's own, else its kind's."""
    f = getattr(design_of(sp), name, None) or getattr(get(sp["kind"]), name)
    return f(sp) if f else None


def _ids(d: Optional[Design], f: Field) -> tuple:
    """The options of a field this design is made with, the first = what a new one has."""
    return tuple(d.only[f.id]) if d is not None and f.id in d.only else f.ids()


def fields(sp: dict) -> tuple:
    """The choices this vehicle has now, in the page's order: ``Field``, ``Number`` or ``Several``, each with its ``group``."""
    d = design_of(sp)
    if d is not None and d.frame is not None:
        return d.frame.fields(sp)
    k = get(sp.get("kind", ""))
    return d.fields if d is not None and d.fields is not None else k.fields if k else ()


def field_of(sp: dict, name: str):
    return next((f for f in fields(sp) if f.id == name), None)


def value(sp: dict, name: str):
    """What a choice comes to: an automatic number worked out, the usual things listed; else what was chosen."""
    d = design_of(sp)
    return d.frame.value(sp, name) if d is not None and d.frame is not None else sp.get(name)


def listed(sp: dict, name: str) -> list:
    """The things in a ``Several`` as they were chosen, or the usual ones: add one or take one out, and hand the list to ``change``. (In
    ``value`` an automatic size has become a number: handed back, it is a chosen one and leaves no room for the next.)"""
    d = design_of(sp)
    return d.frame.layout(sp).listed(name) if d is not None and d.frame is not None and field_of(sp, name) is not None else []


def _framed(sp: dict):
    d = design_of(sp)
    return d.frame if d is not None else None


def get(kind_id: str) -> Optional[Kind]:
    return _KINDS.get(kind_id)


def kinds(group: str = "", offered: bool = False) -> list:
    """All kinds, of one group; ``offered`` True: those with a design to choose from."""
    return [k for k in _KINDS.values() if (not group or k.group == group) and (not offered or designs_of(k.id))]


# --------------------------------------------------------------------------------------------- what fits
def _match(want: dict, sp: dict) -> bool:
    return all(k in sp and (sp[k] in v if isinstance(v, tuple) else sp[k] == v) for k, v in want.items())


def why_not(sp: dict, name: str, option: str) -> str:
    """Why this option does not fit the vehicle's other choices, in plain words; "" = it fits."""
    k = get(sp.get("kind", ""))
    t = {**sp, name: option}
    d = design_of(t)
    if d is not None and d.frame is not None:
        return d.frame.why_not(sp, name, option)
    f = field_of(sp, name) if k else None
    if d is None or name != "design" and (f is None or option not in f.ids()):
        return "This vehicle does not have that choice"
    own = d.fields or k.fields
    for g in own if name == "design" else (f,):
        if t.get(g.id) in g.ids() and t[g.id] not in _ids(d, g):
            return f"{d.title} is not made with {g.label.lower()} '{next(o.label for o in g.options if o.id == t[g.id])}'"
    for r in _rules(k, d):
        if (name == "design" or name in r.a or name in r.b) and r.broken(t):
            return r.why
    bad = legal({**t, **{g.id: _ids(d, g)[0] for g in own if t.get(g.id) not in _ids(d, g)}})
    return bad[0] if bad else ""


def _rules(k: Kind, d: Design) -> tuple:
    return (*RULES, *k.rules, *d.rules)


def options(sp: dict, name: str) -> list:
    """The options of a field that fit the vehicle's other choices (of a ``Several``: what can be added; of a ``Number``: none). ``"design"``: the designs offered that fit them as they are – a page
    that lets the user choose the design first shows ``designs_of(kind)``, and ``change`` lets the others give way."""
    if name == "design":
        return [Option(d.id, d.title, d.weight) for d in designs_of(sp.get("kind", "-")) if not why_not(sp, "design", d.id)]
    f = field_of(sp, name)
    return [o for o in f.options if not why_not(sp, name, o.id)] if f and f.sort not in ("number", "text") else []


def legal(sp: dict) -> list:
    """Where the vehicle (with its trailer) is larger than Directive 96/53/EC allows on the road, in plain words."""
    k, d = get(sp.get("kind", "")), design_of(sp)
    if k is None or d is None or k.group == "machine":
        return []
    out, s, hitch = [], d.size(sp), trait(sp, "hitch")
    row = train(sp) if k.group != "trailer" else [(sp, 0.0)]          # (what hangs behind a trailer is said by what pulls them all)
    if len(row) > LONG["vehicles"]:
        return [f"At most {LONG['vehicles'] - 1} trailers behind one another"]
    for (a, x0), (b, _x1) in zip(row, row[1:]):
        how = trait(b, "hitch")[0]
        if how not in trait(a, "couplings"):
            return [f"\"{_named(b)}\" does not fit {"this vehicle's coupling" if a is sp else 'the coupling of the trailer before it'}: it needs {COUPLED[how]}"]
    if s.special:
        return []

    def over(what, have, most):
        if have > most + 1e-4:
            have = max(have, most + .01) if f"{have:.2f}" == f"{most:.2f}" else have
            out.append(f"{what}: {have:.2f} m, at most {most:.2f} m")
    over("Too long", s.length, LEGAL["length"] + s.longer) if hitch is None or hitch[0] != "fifth_wheel" else None
    over("Too wide", s.width, LEGAL["conditioned" if s.conditioned else "width"])
    over("Too high", s.height, LEGAL["height"])
    if hitch is not None and hitch[0] == "fifth_wheel":
        over("King pin to the trailer's rear", hitch[1][0] - s.rear, LEGAL["king_pin"])
    if k.group == "trailer":
        return out                                                    # (what hangs behind it is said by what pulls them all)
    if len(row) == 1:
        return out
    sizes = [design_of(v).size(v) for v, _x in row]
    if any(z.special for z in sizes[1:]):
        return out
    long, how = any(z.long for z in sizes), trait(row[1][0], "hitch")[0]
    if len(row) > 2 and not long:
        out.append(f"Two trailers go together only in a long combination, up to {LONG['length']:.2f} m")
    over("Too long with its trailer" if len(row) == 2 else "Too long with its trailers", s.front - min(x + z.rear for (_v, x), z in zip(row, sizes)),
         LONG["length"] if long else LEGAL["articulated" if how == "fifth_wheel" else "road_train"] + s.longer)
    lays = [design_of(v).frame.layout(v) if design_of(v).frame is not None else None for v, _x in row]
    if long and all(lays):                                            # (what nobody loaded is empty)
        tonnes = sum(q.gross() for q in lays)
        if tonnes > LONG["weight"] + .05:
            out.append(f"The whole combination weighs {tonnes:.1f} t, at most {LONG['weight']:.0f} t")
    for v, _x in row[1:]:
        out += legal(v)
    return out


COUPLED = {"fifth_wheel": "a fifth wheel", "drawbar": "a coupling for a drawbar", "ball": "a ball"}


def _named(sp: dict) -> str:
    """A vehicle in a sentence: put together from modules by its design's name (a dolly is no link trailer), else by its kind's."""
    d = design_of(sp)
    return d.title if d is not None and d.frame is not None else get(sp["kind"]).title


def train(sp: dict) -> list:
    """The vehicle and what hangs behind it: [(spec, x of its own 0 in the first one's coordinates)]. A coupling that is not there ends at the rear."""
    out, x = [(sp, 0.0)], 0.0
    while True:
        a = out[-1][0]
        t = a.get("trailer")
        if len(out) > 8 or not isinstance(t, dict) or design_of(t) is None or design_of(a) is None or trait(t, "hitch") is None:
            return out
        how, at = trait(t, "hitch")
        eye = (trait(a, "couplings") or {}).get(how) or (design_of(a).size(a).rear, 0.0, 0.0)
        x += eye[0] - at[0]
        out.append((t, x))


def trailers(sp: dict) -> list:
    """The designs of trailers that fit this vehicle's coupling, the most common first."""
    have = trait(sp, "couplings") if design_of(sp) else {}
    return [d for d in designs_of() if get(d.kind).group == "trailer" and trait(new(d.kind, design=d.id), "hitch")[0] in have]


def problems(sp: dict) -> list:
    """What is wrong with a spec, in plain words ([] = all right)."""
    k = get(sp["kind"]) if isinstance(sp.get("kind"), str) else None
    if k is None:
        return [f"This app does not know the vehicle '{str(sp.get('kind', ''))[:60]}'"]
    d = design_of(sp) if isinstance(sp.get("design", ""), str) else None
    if d is None:
        return [f"This app does not know the design '{str(sp.get('design', ''))[:60]}'"]
    behind = behind_it(sp)
    if behind:
        return behind
    if d.frame is not None:
        return d.frame.problems(sp) or legal(sp)
    own = fields(sp)
    out = [f"{f.label}: '{sp.get(f.id, '')}' is not known" for f in own if not f.takes(sp.get(f.id))]
    out = out or [why_not(sp, f.id, sp[f.id]) for f in own if sp[f.id] not in _ids(d, f)]
    return out or [r.why for r in _rules(k, d) if r.broken(sp)] + legal(sp)


def behind_it(sp: dict) -> list:
    """What is wrong with the trailer by itself."""
    t, k = sp.get("trailer"), get(sp["kind"])
    if t is None:
        return []
    if not isinstance(t, dict):
        return ["What hangs behind it is no trailer"]
    got = problems(t)
    if not got and trait(t, "hitch") is None:
        got = [f"A {get(t['kind']).title.lower()} is no trailer"]
    return [f"The trailer: {q}" if k.group != "trailer" else q for q in got]


def _fit(sp: dict, keep: tuple = ()) -> dict:
    """Every field has a choice that fits: what was changed last (``keep``) stays, the others give way."""
    out = dict(sp)
    d = design_of(out)
    own = fields(out)
    for f in own:
        if out.get(f.id) not in (f.ids() if f.id in keep else _ids(d, f)):
            out[f.id] = _ids(d, f)[0]
    for f in sorted(own, key=lambda f: f.id in keep):
        if why_not(out, f.id, out[f.id]):
            fits = options(out, f.id)
            if fits and f.id not in keep:
                out[f.id] = fits[0].id
    t = out.get("trailer")
    if isinstance(t, dict):
        if design_of(t) is not None and trait(t, "hitch")[0] not in trait(out, "couplings"):
            out.pop("trailer")
    return out


# --------------------------------------------------------------------------------------------- the text
DEFAULTS = {"dirt": .25, "state": "AUTO", "seed": 0}
_FREE = ("design", "paint", "dirt", "state", "seed", "plate", "trailer", "made", "use", "quality")        # what every vehicle has beside its fields
_COMMON = (*_FREE, "fmt", "kind")


def new(kind: str, **choices) -> dict:
    """A whole spec: the kind's most common design, its first options, white paint, a plate of its own – and what is said here."""
    from . import paint
    k = get(kind)
    if k is None:
        raise ValueError(f"no vehicle kind '{kind}'")
    sp = {"fmt": FORMAT, "kind": kind, **DEFAULTS, "paint": {"scheme": "white"}}
    sp = change(sp, **{"design": _usual(kind), **choices})
    if k.plates and "plate" not in sp:
        sp["plate"] = paint.plate_text(sp["seed"])
    if k.group == "machine" and "paint" not in choices and design_of(sp).colour:       # nobody paints a machine white (0889a)
        sp["paint"] = {"scheme": "one", "c1": design_of(sp).colour}
    if paint.old_bus(sp) and "paint" not in choices:                                        # nor does an old bus stand there as new (0888d)
        sp["paint"] = {"scheme": "one", "c1": design_of(sp).colour or "RAL 9001", "wear": "worn"}
        sp["dirt"] = choices.get("dirt", paint.WEAR["worn"][1])
    return _dated(sp)


def _dated(sp: dict) -> dict:
    """A new vehicle put together: ``made`` says which of its modules' shapes it has."""
    return {**sp, "made": version_now(sp)} if _framed(sp) is not None else sp


def change(sp: dict, **choices) -> dict:
    """The vehicle with these choices; what no longer fits beside them gives way. An option that is not known is refused."""
    return change_said(sp, **choices)[0]


def change_said(sp: dict, **choices) -> tuple:
    """``change``, and what gave way in plain words: (spec, ["The spare wheel went: …"]). Refused (``ValueError``, a sentence): what cannot
    be however the rest gives way."""
    k = get(sp["kind"])
    choices = copy.deepcopy(choices)                                  # (a list that the caller changes later is not the vehicle's)
    if choices.get("quality") not in (None, FULL):
        raise ValueError(f"Quality: there is no '{str(choices['quality'])[:40]}', only full detail or automatic")
    if choices.get("trailer") is not None:
        wrong = behind_it({**sp, "trailer": choices["trailer"]})
        if wrong:
            raise ValueError(wrong[0])
    if "design" in choices:
        if not isinstance(choices["design"], str):
            raise ValueError(f"{k.title}: there is no design '{str(choices['design'])[:60]}'")
        d = design(choices["design"])
        if d is None or d.kind != k.id:
            raise ValueError(f"{k.title}: there is no design '{choices['design']}'")
        if d.id != sp.get("design"):
            choices.setdefault("made", d.version)
            if d.frame is None:                                 # what only a vehicle put together has
                sp = {n: v for n, v in sp.items() if n in _COMMON or any(f.id == n for f in d.fields or k.fields)}
    d = design_of({**sp, **choices})
    if d is None:
        raise ValueError(problems(sp)[0])
    if d.frame is not None:
        return d.frame.change(sp, choices)
    own = {f.id: f for f in d.fields or k.fields}
    for n, v in choices.items():
        f = own.get(n)
        if f is not None and v not in f.ids():
            raise ValueError(f"{k.title}: {f.label} has no '{v}'")
        if f is not None and v not in _ids(d, f):
            raise ValueError(why_not({**sp, "design": d.id}, n, v))
        if f is None and n not in _FREE:
            raise ValueError(f"{k.title} has no choice '{n}'")
    return _fit({**sp, **choices}, tuple(choices)), []


AS_USUAL: set = set()                                                 # choices whose "standard" says nothing: it is not written (``slots.py``)


def quiet(k: str, v) -> bool:
    """Does this choice of a vehicle put together from modules say no more than that nobody chose?"""
    return v is None or k in AS_USUAL and v == "standard"


FULL = "full"


def is_full(sp: dict) -> bool:
    """Is this vehicle to be shown in full detail (task 1017a)? ``sp["quality"]``: not there = by itself, as its size in the picture asks for."""
    return sp.get("quality") == FULL and can_be_full(sp)


def can_be_full(sp: dict) -> bool:
    """Has it more to show at "Full" than at the other levels?"""
    d = _framed(sp)
    return d is not None and bool(getattr(d, "full", False)) and sp.get("design") in getattr(d, "full_designs", (sp.get("design"),))


def usual_quality(sp: dict) -> dict:
    """The vehicle without what was said about its quality: what is kept as a vehicle of one's own, or put down in numbers, begins as any other."""
    if sp.get("cab_plates"):
        from . import cab_things
        sp = cab_things.without_names(sp)
    return {k: v for k, v in sp.items() if k != "quality"}


def write(sp: dict) -> str:
    """The text a project stores: short, always the same for the same vehicle."""
    auto = _framed(sp) is not None                                    # (None = automatic: not written)
    return json.dumps({k: v for k, v in sp.items() if (k not in DEFAULTS or v != DEFAULTS[k]) and not (auto and quiet(k, v))}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False)


def read(text: str) -> Optional[dict]:
    """A spec from its text, or None when it is none. Unknown words stay in it; ``problems`` names them."""
    try:
        d = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("kind"), str):
        return None
    out = {**DEFAULTS, "fmt": FORMAT, **d}
    out["dirt"] = float(min(1, max(0, out["dirt"]))) if isinstance(out["dirt"], (int, float)) else DEFAULTS["dirt"]
    k = get(out["kind"])
    if k is not None:
        if "design" not in out:                                       # (the first texts had none, and none of them was put together)
            out["design"] = next((d.id for d in designs_of(k.id, False) if d.frame is None), None) or _usual(k.id)
        d = design_of(out)
        out.setdefault("made", d.version if d else 1)
        if d is not None and d.frame is not None:
            return d.frame.read(out)
        for f in d.fields if d is not None and d.fields is not None else k.fields:
            out.setdefault(f.id, _ids(d, f)[0])
    return out


def shape_key(sp: dict) -> str:
    """What the mesh depends on: equal keys share one shape. The version it was made with is part of it."""
    if _framed(sp) is not None:
        if sp.get("cab_plates"):                                      # the shape depends on lettering, but cache keys must not carry names
            sp = {**sp, "cab_plates": hashlib.sha256(json.dumps(sp["cab_plates"], sort_keys=True).encode()).hexdigest()}
        return f"{sp['design']}.{sp.get('made', 1)} " + json.dumps({f.id: sp.get(f.id) for f in fields(sp) if f.shape and not quiet(f.id, sp.get(f.id))}, separators=(",", ":"), sort_keys=True)
    return f"{sp['design']}.{sp.get('made', 1)} " + " ".join(f"{f.id}={sp[f.id]}" for f in fields(sp) if f.shape)


def version_now(sp: dict):
    """What ``made`` says for a vehicle made anew now: the version of its design, and of its modules."""
    d = design_of(sp)
    return d.frame.version(sp) if d.frame is not None else d.version


def title(sp: dict) -> str:
    """"Truck, day cab, box" – the design and what is not its ordinary choice."""
    k, d = get(sp.get("kind", "")), design_of(sp)
    if d is None:
        return k.title if k else sp.get("kind") or "Vehicle"
    if d.frame is not None:
        return d.frame.title(sp)
    more = [next((o.label for o in f.options if o.id == sp.get(f.id)), "") for f in fields(sp) if sp.get(f.id) != _ids(d, f)[0]]
    return ", ".join([d.title] + [m[:1].lower() + m[1:] for m in more if m])


# --------------------------------------------------------------------------------------------- random, from a number
def draw(seed, *what) -> float:
    """0 < u < 1 from the seed and a name: the same on every machine and in every version."""
    h = hashlib.sha256("\x1f".join(str(w) for w in (seed, *what)).encode()).digest()
    return (int.from_bytes(h[:7], "big") + .5) / 2 ** 56


def pick(seed, what: str, choices):
    """One of ``choices`` = [(id, weight)]. Each has its own number, the best one wins: taking others out or adding some
    changes the answer only when the winner itself is touched."""
    good = [(-math.log(draw(seed, what, i)) / w, str(i), i) for i, w in choices if w > 0]
    return min(good)[2] if good else None


def random_spec(seed: int, hold: dict | None = None) -> dict:
    """The vehicle of this number. ``hold`` = what is held, one id or several: ``{"group": "truck"}``, ``{"kind": "van", "scheme":
    "white"}``, ``{"colours": ["RAL 5010", "RAL 3020", "RAL 9016"]}``, ``{"dirt": 0.1}``, ``{"cab": ("day", "sleeper")}``. One design, several, or how often each:
    ``{"design": "van_a"}``, ``("van_a", "van_b")``, ``{"van_a": 3, "van_b": 1}`` (kinds and fields take such numbers too). Only designs on
    offer are drawn, unless one is held by its id. Trucks start from what they are for: ``use``, ``place`` and more to hold – ``truck_uses.Hold``;
    trailers too, when a trailer is asked for (its group, kind or design): ``trailer_uses.Hold``. One behind a truck: ``trailer_uses.random_combination``."""
    from . import bus_uses, paint, trailer_uses, truck_uses
    hold = dict(hold or {})

    def held(n):
        v = hold.get(n)
        if isinstance(v, dict):
            v = [i for i, w in v.items() if w > 0]
        return None if v is None else tuple(v) if isinstance(v, (list, tuple, set)) else (v,)

    def allowed(n, ids):
        h = held(n)
        return [i for i in ids if h is None or i in h]

    def weight(n, i, w):
        return hold[n][i] if isinstance(hold.get(n), dict) else w or (1e-6 if held(n) else 0)

    def fitting(k):
        return [d for d in designs_of(k.id, offered=not held("design")) if d.id in allowed("design", [d.id])
                and all(set(held(f.id)) & set(_ids(d, f)) for f in (d.fields or k.fields) if held(f.id) is not None and d.frame is None)]

    groups = {get(design(i).kind).group for i in held("design") or () if design(i)} or {get(i).group for i in held("kind") or () if get(i)} or set(held("group") or ())
    if {"use", "place"} & set(hold):
        if bus_uses.meant(hold):
            return bus_uses.random_bus(seed, hold)
        return (trailer_uses.random_trailer if groups == {"trailer"} else truck_uses.random_truck)(seed, hold)
    unknown = set(held("design") or ()) - set(_DESIGNS)
    ks = {k.id: fitting(k) for k in kinds() if (k.group != "trailer" or any(held(n) for n in ("group", "kind", "design"))) and (held("group") is None or k.group in held("group")) and k.id in allowed("kind", [k.id])}
    kid = pick(seed, "kind", [(i, weight("kind", i, get(i).weight or (1e-6 if held("design") else 0))) for i, ds in ks.items() if ds])
    if unknown or kid is None:
        raise ValueError("No vehicle fits what is held")
    if get(kid).group == "trailer":                                          # (a start the table has no way for is drawn from its own choices)
        only = {d.id for i, ds in ks.items() if get(i).group == "trailer" for d in ds}
        if only & trailer_uses.designs() and set(held("design") or ()) <= trailer_uses.designs():
            return trailer_uses.random_trailer(seed, hold, tuple(sorted(only)))
    if truck_uses.has(kid) and all(d.frame is not None for d in ks[kid]):
        return truck_uses.random_truck(seed, hold, tuple(d.id for d in ks[kid]))
    if kid == "bus" and (known := tuple(d.id for d in ks[kid] if bus_uses.draws(d.id, int(hold.get("version") or 0)))):
        return bus_uses.random_bus(seed, hold, known)
    k = get(kid)
    did = pick(seed, "design", [(d.id, weight("design", d.id, d.weight)) for d in ks[kid]]) or ks[kid][0].id
    d = design(did)
    sp = {"fmt": FORMAT, "kind": kid, "design": did, "made": d.version, **DEFAULTS, "seed": int(seed)}
    if d.frame is not None:
        sp = d.frame.random(sp, seed, held)
    own = fields(sp) if d.frame is None else ()
    order = sorted(own, key=lambda f: held(f.id) is None)                   # what is held first: the others fit round it
    for f in order:
        ok = [(o.id, weight(f.id, o.id, o.weight)) for o in f.options if o.id in allowed(f.id, f.ids()) and not why_not(sp, f.id, o.id)]
        sp[f.id] = pick(seed, f.id, ok) or next((o.id for o in f.options if not why_not(sp, f.id, o.id)), _ids(d, f)[0])
    sp = {**{f.id: sp[f.id] for f in own}, **sp}
    sp["paint"] = paint.random_paint(seed, sp, held("scheme"), held("colours"), held("kit"))
    dirt = held("dirt")
    sp["dirt"] = float(dirt[0]) if dirt else round(.05 + .75 * draw(seed, "dirt") ** 1.8, 2)
    st = held("state")
    sp["state"] = st[0] if st else "AUTO"
    if k.plates:
        sp["plate"] = paint.plate_text(seed)
    return _dated(sp) if d.frame is not None else _fit(sp, tuple(n for n in hold if any(f.id == n for f in own)))
