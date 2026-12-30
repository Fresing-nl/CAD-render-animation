"""A boat as one small text of choices (task 0837c1; no Blender) – the way and the words of ``core/vehicles/spec.py``.

A **kind** (``Kind``: ctv, small, …) lists its **fields**; a **design** (``Design``) is the whole look of one boat of a kind: it makes
the shape, says which of the kind's choices it is made with and how she floats (``core/vessel_kinds.Kind``). A **spec** is a plain
dict: the kind, the design, one choice per field, plus paint, wear, lamps' state, name, home port and seed; ``write`` / ``read`` turn
it into the text a project stores. What this app does not know (a newer app's words) is kept as it is.

A design may be **put together from modules** (``Design.frame``: ``ship_frame.py``, task 0890a): then the frame says which choices there are, what
fits and what gives way – ``fields``, ``value``, ``listed``, ``change_said``, the words of ``core/vehicles/spec.py``.

``random_spec(seed, hold)``: the same seed gives the same boat; every choice draws its own number, so holding one leaves the others.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Callable, Optional

from ..lamps import SEA_STATES
from ..ship_setup import COMPANY, NAMES, OWN, PAINT_KEYS, PORT, SCHEME, clean_name

FORMAT = 1
GROUPS = {"wind": "Offshore wind", "small": "Small boats", "harbour": "Tugs and harbour", "cargo": "Supply and cargo", "flat": "Barges and jack-ups", "big": "Big ships"}
STATES = ("AUTO", *SEA_STATES)
WORDS = {"fmt", "kind", "design", "made", "paint", "dirt", "state", "name", "port", "seed", "group", "scheme"}     # no field may be called so


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    weight: float = 1.0                 # how often it is seen; 0 = never at random


@dataclass(frozen=True)
class Field:
    """One choice of a kind. The first option is what a new boat has. ``shape`` False: it changes no mesh."""
    id: str
    label: str
    options: tuple
    shape: bool = True

    def ids(self) -> tuple:
        return tuple(o.id for o in self.options)


@dataclass(frozen=True)
class Rule:
    """Two sets of choices that do not go together, and why. A value may be a tuple of ids."""
    a: dict
    b: dict
    why: str

    def broken(self, sp: dict) -> bool:
        return _match(self.a, sp) and _match(self.b, sp)


@dataclass(frozen=True)
class Size:
    """Metres over all: from ``stern`` to ``bow`` (x), width, height of the highest point over the water, how deep she goes with all that
    hangs below her."""
    stern: float
    bow: float
    width: float
    height: float
    deep: float

    @property
    def length(self) -> float:
        return self.bow - self.stern


@dataclass(frozen=True)
class Kind:
    id: str
    title: str
    group: str
    fields: tuple
    weight: float = 1.0                 # how often it is seen; 0 = never at random
    rules: tuple = ()

    def field(self, name: str) -> Optional[Field]:
        return next((f for f in self.fields if f.id == name), None)


@dataclass(frozen=True)
class Design:
    """The whole look of one boat: hull, house, windows, mast, gear. Load, paint, name and wear are choices within it."""
    id: str                             # its file's name; never changes: saved projects name it
    title: str
    kind: str
    size: Callable                      # size(sp) -> Size
    make: Callable                      # make(sp, level) -> model.Model
    floats: Callable                    # floats(sp) -> vessel_kinds.Kind: weight, draught, stability, speed
    version: int = 1                    # raise it when the shape gets better: boats that lie somewhere keep the old one
    weight: float = 1.0                 # how often it is seen among its kind's designs
    offered: bool = True                # False: a draft or an old one – never shown, never at random, still made when asked for by id
    only: dict = field(default_factory=dict)    # {"load": ("clear", "crane")}: the choices it is made with, the first = what a new one has
    rules: tuple = ()
    scheme: str = "BLUE"                # a paint that suits it (``ship_setup.SCHEMES``): its picture, the choice sheet, a new boat
    about: str = ""                     # one plain sentence for the page
    frame: Optional[object] = None      # put together from modules: this answers what there is and what fits (ship_frame.ShipFrame)


_KINDS: dict = {}
_DESIGNS: dict = {}


def register(kind: Kind) -> Kind:
    if kind.id in _KINDS:
        raise ValueError(f"boat kind '{kind.id}' is there already")
    if kind.group not in GROUPS:
        raise ValueError(f"boat kind '{kind.id}': no group '{kind.group}'")
    for f in kind.fields:
        if f.id in WORDS or not f.options or len(set(f.ids())) != len(f.options):
            raise ValueError(f"boat kind '{kind.id}': the field '{f.id}' cannot be used like this")
    _KINDS[kind.id] = kind
    return kind


def unregister(kind_id: str) -> None:
    """Take a kind with its designs out again (tests)."""
    _KINDS.pop(kind_id, None)
    for d in [d.id for d in _DESIGNS.values() if d.kind == kind_id]:
        _DESIGNS.pop(d)


def register_design(d: Design) -> Design:
    if d.id in _DESIGNS:
        raise ValueError(f"boat design '{d.id}' is there already")
    k = _KINDS.get(d.kind)
    if k is None:
        raise ValueError(f"boat design '{d.id}': no kind '{d.kind}'")
    if d.scheme not in SCHEME:
        raise ValueError(f"boat design '{d.id}': no paint '{d.scheme}'")
    for n, ids in d.only.items():
        f = k.field(n)
        if f is None or not ids or isinstance(ids, str) or set(ids) - set(f.ids()):
            raise ValueError(f"boat design '{d.id}': its kind has no choice {n} = {ids}")
    _DESIGNS[d.id] = d
    return d


def unregister_design(design_id: str) -> None:
    _DESIGNS.pop(design_id, None)


def design(design_id: str) -> Optional[Design]:
    return _DESIGNS.get(design_id)


def designs_of(kind: str = "", offered: bool = True) -> list:
    """The designs to choose from, the most common first. ``offered`` False: drafts and old ones too."""
    return sorted((d for d in _DESIGNS.values() if (not kind or d.kind == kind) and (d.offered or not offered)), key=lambda d: (-d.weight, d.id))


def design_of(sp: dict) -> Optional[Design]:
    """The boat's design; None when this app does not know it."""
    i = sp.get("design")
    d = _DESIGNS.get(i) if isinstance(i, str) else None
    return d if d is not None and d.kind == sp.get("kind") else None


def _framed(sp: dict):
    d = design_of(sp)
    return d.frame if d is not None else None


def legal(_sp: dict) -> list:
    """(No law says how large a ship may be: ``modular.Frame`` asks.)"""
    return []


def fields(sp: dict) -> tuple:
    """The choices this boat has now, in the page's order; put together: ``vehicles.spec``'s ``Field``, ``Number``, ``Several``, each with its ``group``."""
    fr, k = _framed(sp), get(sp.get("kind", ""))
    return fr.fields(sp) if fr is not None else k.fields if k else ()


def field_of(sp: dict, name: str):
    return next((f for f in fields(sp) if f.id == name), None)


def value(sp: dict, name: str):
    """What a choice comes to: an automatic number worked out, the usual things listed; else what was chosen."""
    fr = _framed(sp)
    return fr.value(sp, name) if fr is not None else sp.get(name)


def listed(sp: dict, name: str) -> list:
    """The things in a ``Several`` as they were chosen, or the usual ones: add one or take one out, and hand the list to ``change``."""
    fr = _framed(sp)
    return fr.layout(sp).listed(name) if fr is not None and field_of(sp, name) is not None else []


def get(kind_id: str) -> Optional[Kind]:
    return _KINDS.get(kind_id)


def kinds(group: str = "", offered: bool = False) -> list:
    """All kinds, of one group; ``offered`` True: those with a design to choose from."""
    return [k for k in _KINDS.values() if (not group or k.group == group) and (not offered or designs_of(k.id))]


def floats(sp: dict):
    """How she floats and sails: a ``core/vessel_kinds.Kind``."""
    return design_of(sp).floats(sp)


# --------------------------------------------------------------------------------------------- what fits
def _match(want: dict, sp: dict) -> bool:
    return all(k in sp and (sp[k] in v if isinstance(v, tuple) else sp[k] == v) for k, v in want.items())


def _ids(d: Optional[Design], f: Field) -> tuple:
    return tuple(d.only[f.id]) if d is not None and f.id in d.only else f.ids()


def why_not(sp: dict, name: str, option: str) -> str:
    """Why this option does not fit the boat's other choices, in plain words; "" = it fits."""
    k = get(sp.get("kind", ""))
    f = k.field(name) if k else None
    t = {**sp, name: option}
    d = design_of(t)
    if d is not None and d.frame is not None:
        return d.frame.why_not(sp, name, option)
    if d is None or name != "design" and (f is None or option not in f.ids()):
        return "This boat does not have that choice"
    for g in k.fields if name == "design" else (f,):
        if t.get(g.id) in g.ids() and t[g.id] not in _ids(d, g):
            return f"{d.title} is not made with {g.label.lower()} '{next(o.label for o in g.options if o.id == t[g.id])}'"
    return next((r.why for r in (*k.rules, *d.rules) if (name == "design" or name in r.a or name in r.b) and r.broken(t)), "")


def options(sp: dict, name: str) -> list:
    """The options of a field that fit the boat's other choices; ``"design"``: the designs offered that fit them as they are."""
    if name == "design":
        return [Option(d.id, d.title, d.weight) for d in designs_of(sp.get("kind", "-")) if not why_not(sp, "design", d.id)]
    f = field_of(sp, name)
    return [o for o in f.options if not why_not(sp, name, o.id)] if f and getattr(f, "sort", "one") != "number" else []


def _common_faults(sp: dict) -> list:
    """What is wrong with what every boat has: lights, wear, paint, names."""
    def number(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float("inf")
    out = [f"{label}: '{str(sp[n])[:40]}' is not a number" for n, label in (("dirt", "Wear"), ("seed", "Her number")) if n in sp and not number(sp[n])]
    out += [f"{label}: '{str(sp[n])[:40]}' is not a text" for n, label in (("name", "Name"), ("port", "Home port")) if n in sp and not isinstance(sp[n], str)]
    if "state" in sp and not (isinstance(sp["state"], str) and sp["state"] in STATES):
        out.append(f"This app does not know the state '{str(sp['state'])[:40]}' of a ship's lights")
    p = sp.get("paint", {"scheme": COMPANY})
    if not isinstance(p, dict):
        return [*out, f"Paint: '{str(p)[:40]}' is not a paint"]
    s = p.get("scheme")
    if not isinstance(s, str) or s not in SCHEME and s not in (COMPANY, OWN):
        out.append(f"This app does not know the paint '{str(s)[:40]}'" if s else "Her paint has no name")
    bad = [c for c in PAINT_KEYS if c in p and not (isinstance(p[c], (list, tuple)) and len(p[c]) == 3 and all(number(v) for v in p[c]))]
    return out + ["Her own colours are three numbers each: red, green and blue"] * bool(bad)


def problems(sp: dict) -> list:
    """What is wrong with a spec, in plain words ([] = all right)."""
    bad = _common_faults(sp)
    if bad:
        return bad
    k = get(sp.get("kind", "")) if isinstance(sp.get("kind", ""), str) else None
    if k is None:
        return [f"This app does not know the boat '{sp.get('kind', '')}'"]
    d = design_of(sp)
    if d is None:
        return [f"This app does not know the design '{sp.get('design', '')}'"]
    if d.frame is not None:
        return d.frame.problems(sp)
    out = [f"{f.label}: '{sp.get(f.id, '')}' is not known" for f in k.fields if sp.get(f.id) not in f.ids()]
    out = out or [why_not(sp, f.id, sp[f.id]) for f in k.fields if sp[f.id] not in _ids(d, f)]
    return out or [r.why for r in (*k.rules, *d.rules) if r.broken(sp)]


def _fit(sp: dict, keep: tuple = ()) -> dict:
    """Every field has a choice that fits: what was changed last (``keep``) stays, the others give way."""
    k, out = get(sp["kind"]), dict(sp)
    d = design_of(out)
    for f in k.fields:
        if out.get(f.id) not in (f.ids() if f.id in keep else _ids(d, f)):
            out[f.id] = _ids(d, f)[0]
    for f in sorted(k.fields, key=lambda f: f.id in keep):
        if why_not(out, f.id, out[f.id]) and f.id not in keep:
            fits = options(out, f.id)
            if fits:
                out[f.id] = fits[0].id
    return out


# --------------------------------------------------------------------------------------------- the text
DEFAULTS = {"dirt": .25, "state": "AUTO", "seed": 0}
_FREE = ("design", "paint", "dirt", "state", "name", "port", "seed", "made")            # what every boat has beside its fields
_COMMON = (*_FREE, "fmt", "kind")


def new(kind: str, **choices) -> dict:
    """A whole spec: the kind's most common design in the paint that suits it, its first options, an invented name – and what is said here."""
    k = get(kind)
    if k is None:
        raise ValueError(f"no boat kind '{kind}'")
    got = designs_of(kind) or designs_of(kind, offered=False)
    if not got:
        raise ValueError(f"The boat kind '{kind}' has no design")
    d = design(choices.get("design", got[0].id))
    if d is None or d.kind != kind:
        raise ValueError(f"{k.title} has no design '{str(choices.get('design'))[:40]}'")
    seed = int(choices.get("seed", 0))
    sp = {"fmt": FORMAT, "kind": kind, "design": d.id, "made": d.version, **DEFAULTS, "paint": {"scheme": d.scheme},
          "name": pick(seed, "name", [(n, 1) for n in NAMES]), "port": PORT, **({f.id: _ids(d, f)[0] for f in k.fields} if d.frame is None else {})}
    if d.frame is not None:
        sp = _dated(d.frame.read(sp))
    return change(sp, **{n: v for n, v in choices.items() if n != "design"}) if choices else sp


def _dated(sp: dict) -> dict:
    """``made`` says which of its modules' shapes a boat put together has."""
    fr = _framed(sp)
    return sp if fr is None else {**sp, "made": fr.version(sp)}


def change(sp: dict, **choices) -> dict:
    """The spec with other choices; what no longer fits beside them gives way. A wrong value is refused in words."""
    return change_said(sp, **choices)[0]


def change_said(sp: dict, **choices) -> tuple:
    """``change``, and what gave way in plain words: (spec, ["The helideck went: …"]). Refused (``ValueError``, a sentence): what cannot be however the
    rest gives way."""
    bad = _common_faults({**sp, **choices})
    if bad:
        raise ValueError(bad[0])
    d = design_of({**sp, **choices})
    if d is None:
        raise ValueError(f"This app does not know the design '{str({**sp, **choices}.get('design', ''))[:40]}'")
    if d.frame is None:
        if _framed(sp) is not None:                                   # (from one put together to one that is not: what only that one has goes)
            sp = {n: v for n, v in sp.items() if n in _COMMON}
        return _change(sp, choices), []
    got, said = d.frame.change(sp, choices)
    if d.id != sp.get("design"):
        got = _dated(got)
    return _common(got), said


def _common(out: dict) -> dict:
    if out["state"] not in STATES:
        raise ValueError(f"no state '{out['state']}' of a ship's lights")
    out["dirt"] = min(1.0, max(0.0, float(out["dirt"])))
    out["name"], out["port"], out["paint"] = clean_name(out["name"]), clean_name(out["port"]), clean_paint(out["paint"])
    return out


def _change(sp: dict, choices: dict) -> dict:
    k, out = get(sp["kind"]), {**sp}
    for n, v in choices.items():
        f = k.field(n)
        if f is not None and v not in f.ids():
            raise ValueError(f"{k.title}: no {f.label.lower()} '{v}'")
        if f is None and n not in ("design", "paint", "dirt", "state", "name", "port", "seed"):
            raise ValueError(f"{k.title}: no choice '{n}'")
        out[n] = v
    d = design_of(out)
    if d is None:
        raise ValueError(f"'{k.id}' has no design '{out.get('design')}'")
    out["made"] = d.version
    return _fit(_common(out), tuple(n for n in choices if k.field(n)))


def clean_paint(p: dict) -> dict:
    """``{"scheme": …}`` and, for the company's or own colours, linear numbers by ``ship_setup.PAINT_KEYS``."""
    s = p.get("scheme", "")
    if s not in SCHEME and s not in (COMPANY, OWN):
        raise ValueError(f"no paint '{s}'")
    return {"scheme": s, **{c: [round(float(v), 5) for v in p[c]] for c in PAINT_KEYS if c in p}}


def colours(sp: dict) -> dict:
    """{"hull": (r, g, b), "boot" …}: her paint as linear numbers, with the colour her name is written in (``mark``)."""
    from ..ship_setup import TODAY, mark_colour
    p = sp["paint"]
    base = SCHEME[p["scheme"]][3] if p["scheme"] in SCHEME else TODAY
    out = {k: tuple(p.get(k, base[k])) for k in PAINT_KEYS}
    out["mark"] = mark_colour(out["hull"])
    return out


def title(sp: dict) -> str:
    d = design_of(sp)
    return d.frame.title(sp) if d is not None and d.frame is not None else d.title if d else str(sp.get("design", ""))


def write(sp: dict) -> str:
    if _framed(sp) is not None:                                       # (None = automatic: not written)
        sp = {k: v for k, v in sp.items() if v is not None}
    return json.dumps(sp, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


def read(text: str) -> dict:
    """The spec of a stored text; {} when it is none."""
    try:
        sp = json.loads(text)
    except (TypeError, ValueError):
        return {}
    if not isinstance(sp, dict) or "kind" not in sp or "design" not in sp:
        return {}
    sp = {**DEFAULTS, **sp}
    fr = _framed(sp)
    return sp if fr is None else fr.read({"fmt": FORMAT, "made": 1, "name": NAMES[0], "port": PORT, "paint": {"scheme": design_of(sp).scheme}, **sp})


def shape_key(sp: dict) -> str:
    """What the mesh depends on: design, version, the fields that change it, the name and port painted on her."""
    k = get(sp["kind"])
    if _framed(sp) is not None:
        return "|".join([sp["design"], str(sp["made"]), sp["name"], sp["port"], json.dumps({f.id: sp[f.id] for f in fields(sp) if f.shape and sp.get(f.id) is not None}, separators=(",", ":"), sort_keys=True)])
    return "|".join([sp["design"], str(sp["made"]), sp["name"], sp["port"], *(f"{f.id}={sp[f.id]}" for f in k.fields if f.shape)])


# --------------------------------------------------------------------------------------------- random
def number(seed, what: str) -> float:
    """0 … 1, its own for every ``what``."""
    return int.from_bytes(hashlib.sha256(f"{seed}|{what}".encode()).digest()[:7], "big") / float(1 << 56)


def pick(seed, what: str, table: list):
    """One of [(value, weight)]; adding a value moves the others as little as possible (each draws its own number)."""
    best = [(number(seed, f"{what}|{v}") ** (1.0 / w), v) for v, w in table if w > 0]
    return max(best)[1] if best else None


def random_spec(seed: int, hold: dict | None = None) -> dict:
    """A boat from a number. ``hold`` = {"group" | "kind" | "design" | a field | "scheme" | "dirt" | "state" | "name": value or tuple}."""
    hold = dict(hold or {})

    def table(what, items):
        h = hold.get(what)
        if h is None:
            return items
        h = h if isinstance(h, (tuple, list, set)) else (h,)
        return [(v, w or 1) for v, w in items if v in h]
    if "design" in hold:
        ids = hold["design"] if isinstance(hold["design"], (tuple, list, set)) else (hold["design"],)
        ks = {design(i).kind for i in ids if design(i)}
    else:
        ks = {k.id for k in kinds(hold.get("group", ""), offered=True)}
    kind = pick(seed, "kind", table("kind", [(k.id, k.weight) for k in kinds() if k.id in ks]))
    ds = table("design", [(d.id, d.weight) for d in designs_of(kind or "-", offered="design" not in hold)])
    did = pick(seed, "design", ds)
    if did is None:
        raise ValueError("No boat fits what is held")
    sp = new(kind, design=did, seed=int(seed))
    fr = design(did).frame
    if fr is not None:
        sp = _dated(fr.random(sp, int(seed), lambda n: None if hold.get(n) is None else tuple(hold[n]) if isinstance(hold[n], (tuple, list, set)) else (hold[n],)))
    for f in get(kind).fields if fr is None else ():
        got = pick(seed, f.id, table(f.id, [(o.id, o.weight) for o in options(sp, f.id)]))
        if got is not None:
            sp = change(sp, **{f.id: got})
    sp = change(sp, paint={"scheme": pick(seed, "scheme", table("scheme", [(s, 1) for s in SCHEME])) or design(did).scheme},
                dirt=hold.get("dirt", round(.1 + .5 * number(seed, "dirt"), 2)), state=hold.get("state", "AUTO"))
    return change(sp, name=hold["name"]) if "name" in hold else sp
