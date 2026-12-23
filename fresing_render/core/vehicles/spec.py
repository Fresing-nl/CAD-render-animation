"""A vehicle as one small text of choices (task 0836b; no Blender).

A **kind** (``Kind``: van, truck, …) lists its **fields** (cab, body, doors …), what does not go together (``Rule``) and
makes its shape. A **spec** is a plain dict with one choice per field, plus paint, dirt, lamps' state, plate and seed;
``write`` / ``read`` turn it into the text a project stores. Whoever shows choices asks ``options(sp, field)``: only what
fits is in it. Everything the app does not know (a newer app's words) is kept as it is.

``random_spec(seed, hold)``: the same seed gives the same vehicle. Every choice draws its own number from the seed, so holding
one choice – or a later version that offers more – leaves the others as they were wherever that is possible.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Callable, Optional

FORMAT = 1
GROUPS = {"van": "Vans", "truck": "Trucks", "trailer": "Trailers", "car": "Cars", "machine": "Machines on wheels"}
STATES = ("AUTO", "OFF", "PARKED", "DRIVING", "BRAKING", "TURN_LEFT", "TURN_RIGHT", "HAZARD", "WORKING", "REVERSING")

# Directive 96/53/EC, Annex I (weights and sizes in the EU), read on 23 Dec 2026 in the version of 31 Dec 2020:
# https://www.legislation.gov.uk/eudr/1996/53/annex/I – 1.1 lengths, 1.2 width, 1.3 height, 1.6 king pin to the rear, 1.8 the
# loading areas of a road train
LEGAL = {"length": 12.00, "articulated": 16.50, "road_train": 18.75, "width": 2.55, "conditioned": 2.60, "height": 4.00,
         "king_pin": 12.00}
LEGAL_SOURCE = "https://www.legislation.gov.uk/eudr/1996/53/annex/I"


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    weight: float = 1.0                 # how often it is seen; 0 = never at random


@dataclass(frozen=True)
class Field:
    """One choice of a kind. The first option is what a new vehicle has. ``shape`` False: it changes no mesh."""
    id: str
    label: str
    options: tuple
    shape: bool = True

    def ids(self) -> tuple:
        return tuple(o.id for o in self.options)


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

    @property
    def length(self) -> float:
        return self.front - self.rear


@dataclass(frozen=True)
class Kind:
    id: str
    title: str
    group: str
    fields: tuple
    size: Callable                      # size(sp) -> Size
    make: Callable                      # make(sp, level, split) -> kit.Model
    version: int = 1                    # raise it when the shape gets better: vehicles that stand somewhere keep the old one
    weight: float = 1.0                 # how often it is seen; 0 = never at random
    rules: tuple = ()
    zones: Callable = lambda sp: False  # has a body of its own behind the cab (paint "cab in one, body in another")
    waist: Callable = lambda sp: 1.0    # the height of a two-colour line
    couplings: Callable = lambda sp: {}     # what it can pull: {"fifth_wheel" | "drawbar" | "ball": (x, y, z)}
    hitch: Optional[Callable] = None    # a trailer: hitch(sp) -> (type, (x, y, z) of its king pin or eye)
    plates: bool = True

    def field(self, name: str) -> Optional[Field]:
        return next((f for f in self.fields if f.id == name), None)


_KINDS: dict = {}


def register(kind: Kind) -> Kind:
    """Add a kind; a used id is refused."""
    if kind.id in _KINDS:
        raise ValueError(f"vehicle kind '{kind.id}' is there already")
    if kind.group not in GROUPS:
        raise ValueError(f"vehicle kind '{kind.id}': no group '{kind.group}'")
    taken = {"kind", "made", "fmt", "paint", "dirt", "state", "plate", "seed", "trailer", "group", "colours", "scheme"}
    for f in kind.fields:
        if f.id in taken or not f.options or len(set(f.ids())) != len(f.options):
            raise ValueError(f"vehicle kind '{kind.id}': the field '{f.id}' cannot be used like this")
    _KINDS[kind.id] = kind
    return kind


def unregister(kind_id: str) -> None:
    """Take a kind out again (tests)."""
    _KINDS.pop(kind_id, None)


def get(kind_id: str) -> Optional[Kind]:
    return _KINDS.get(kind_id)


def kinds(group: str = "") -> list:
    return [k for k in _KINDS.values() if not group or k.group == group]


# --------------------------------------------------------------------------------------------- what fits
def _match(want: dict, sp: dict) -> bool:
    return all(k in sp and (sp[k] in v if isinstance(v, tuple) else sp[k] == v) for k, v in want.items())


def why_not(sp: dict, name: str, option: str) -> str:
    """Why this option does not fit the vehicle's other choices, in plain words; "" = it fits."""
    k = get(sp.get("kind", ""))
    f = k.field(name) if k else None
    if f is None or option not in f.ids():
        return "This vehicle does not have that choice"
    t = {**sp, name: option}
    for r in (*RULES, *k.rules):
        if (name in r.a or name in r.b) and r.broken(t):
            return r.why
    full = {**{g.id: g.options[0].id for g in k.fields}, **t}
    bad = legal(full)
    return bad[0] if bad else ""


def options(sp: dict, name: str) -> list:
    """The options of a field that fit the vehicle's other choices."""
    k = get(sp.get("kind", ""))
    f = k.field(name) if k else None
    return [o for o in f.options if not why_not(sp, name, o.id)] if f else []


def legal(sp: dict) -> list:
    """Where the vehicle (with its trailer) is larger than Directive 96/53/EC allows on the road, in plain words."""
    k = get(sp.get("kind", ""))
    if k is None or k.group == "machine":
        return []
    out, s = [], k.size(sp)

    def over(what, have, most):
        if have > most + 1e-4:
            out.append(f"{what}: {have:.2f} m, at most {most:.2f} m")
    over("Too long", s.length, LEGAL["length"]) if k.group != "trailer" or k.hitch(sp)[0] != "fifth_wheel" else None
    over("Too wide", s.width, LEGAL["conditioned" if s.conditioned else "width"])
    over("Too high", s.height, LEGAL["height"])
    if k.group == "trailer" and k.hitch(sp)[0] == "fifth_wheel":
        over("King pin to the trailer's rear", k.hitch(sp)[1][0] - s.rear, LEGAL["king_pin"])
    t = sp.get("trailer")
    tk = get(t.get("kind", "")) if isinstance(t, dict) else None
    if tk is not None and tk.hitch is not None:
        how, at = tk.hitch(t)
        eye = k.couplings(sp).get(how)
        if eye is None:
            out.append(f"The {tk.title.lower()} does not fit this vehicle's coupling")
        else:
            rear = eye[0] - at[0] + tk.size(t).rear
            over("Too long with its trailer", s.front - min(rear, s.rear), LEGAL["articulated" if how == "fifth_wheel" else "road_train"])
            out += legal(t)
    return out


def trailers(sp: dict) -> list:
    """The trailer kinds that fit this vehicle's coupling."""
    k = get(sp.get("kind", ""))
    have = k.couplings(sp) if k else {}
    return [t for t in kinds("trailer") if t.hitch(new(t.id))[0] in have]


def problems(sp: dict) -> list:
    """What is wrong with a spec, in plain words ([] = all right)."""
    k = get(sp.get("kind", ""))
    if k is None:
        return [f"This app does not know the vehicle '{sp.get('kind', '')}'"]
    out = []
    for f in k.fields:
        if sp.get(f.id) not in f.ids():
            out.append(f"{f.label}: '{sp.get(f.id, '')}' is not known")
    if out:
        return out
    out += [r.why for r in (*RULES, *k.rules) if r.broken(sp)]
    return out + legal(sp)


def _fit(sp: dict, keep: tuple = ()) -> dict:
    """Every field has a choice that fits: what was changed last (``keep``) stays, the others give way."""
    k, out = get(sp["kind"]), dict(sp)
    for f in k.fields:
        if out.get(f.id) not in f.ids():
            out[f.id] = f.options[0].id
    for f in sorted(k.fields, key=lambda f: f.id in keep):
        if why_not(out, f.id, out[f.id]):
            fits = options(out, f.id)
            if fits and f.id not in keep:
                out[f.id] = fits[0].id
    t = out.get("trailer")
    if isinstance(t, dict):
        tk = get(t.get("kind", ""))
        if tk is not None and tk.hitch(t)[0] not in k.couplings(out):
            out.pop("trailer")
    return out


# --------------------------------------------------------------------------------------------- the text
DEFAULTS = {"dirt": .25, "state": "AUTO", "seed": 0}


def new(kind: str, **choices) -> dict:
    """A whole spec: the kind's first options, white paint, a plate of its own – and what is said here."""
    from . import paint
    k = get(kind)
    if k is None:
        raise ValueError(f"no vehicle kind '{kind}'")
    sp = {"fmt": FORMAT, "kind": kind, "made": k.version, **{f.id: f.options[0].id for f in k.fields}, **DEFAULTS}
    sp["paint"] = {"scheme": "white"}
    sp = change(sp, **choices)
    if k.plates and "plate" not in sp:
        sp["plate"] = paint.plate_text(sp["seed"])
    return sp


def change(sp: dict, **choices) -> dict:
    """The vehicle with these choices; what no longer fits beside them gives way. An option that is not known is refused."""
    k = get(sp["kind"])
    for n, v in choices.items():
        f = k.field(n)
        if f is not None and v not in f.ids():
            raise ValueError(f"{k.title}: {f.label} has no '{v}'")
        if f is None and n not in ("paint", "dirt", "state", "seed", "plate", "trailer", "made"):
            raise ValueError(f"{k.title} has no choice '{n}'")
    return _fit({**sp, **choices}, tuple(choices))


def write(sp: dict) -> str:
    """The text a project stores: short, always the same for the same vehicle."""
    return json.dumps({k: v for k, v in sp.items() if k not in DEFAULTS or v != DEFAULTS[k]}, sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False)


def read(text: str) -> Optional[dict]:
    """A spec from its text, or None when it is none. Unknown words stay in it; ``problems`` names them."""
    try:
        d = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(d, dict) or not isinstance(d.get("kind"), str):
        return None
    out = {**DEFAULTS, "fmt": FORMAT, **d}
    out["dirt"] = min(1.0, max(0.0, float(out["dirt"]))) if isinstance(out["dirt"], (int, float)) else DEFAULTS["dirt"]
    k = get(out["kind"])
    if k is not None:
        out.setdefault("made", k.version)
        for f in k.fields:
            out.setdefault(f.id, f.options[0].id)
    return out


def shape_key(sp: dict) -> str:
    """What the mesh depends on: equal keys share one shape. The version it was made with is part of it."""
    k = get(sp["kind"])
    return f"{sp['kind']}.{sp.get('made', k.version)} " + " ".join(f"{f.id}={sp[f.id]}" for f in k.fields if f.shape)


def title(sp: dict) -> str:
    """"Truck, day cab, box" – the kind and what is not the ordinary choice."""
    k = get(sp.get("kind", ""))
    if k is None:
        return sp.get("kind") or "Vehicle"
    more = [next((o.label for o in f.options if o.id == sp.get(f.id)), "") for f in k.fields if sp.get(f.id) != f.options[0].id]
    return ", ".join([k.title] + [m[:1].lower() + m[1:] for m in more if m])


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
    "white"}``, ``{"colours": ["RAL 5010", "RAL 3020", "RAL 9016"]}``, ``{"dirt": 0.1}``, ``{"cab": ("day", "sleeper")}``."""
    from . import paint
    hold = dict(hold or {})

    def held(n):
        v = hold.get(n)
        return None if v is None else tuple(v) if isinstance(v, (list, tuple, set)) else (v,)

    def allowed(n, ids):
        h = held(n)
        return [i for i in ids if h is None or i in h]
    ks = [k for k in kinds() if k.hitch is None and (held("group") is None or k.group in held("group")) and k.id in allowed("kind", [k.id])
          and all(set(held(f.id)) & set(f.ids()) for f in k.fields if held(f.id))]
    if not ks:
        raise ValueError("No vehicle fits what is held")
    kid = pick(seed, "kind", [(k.id, k.weight or (1e-6 if held("kind") else 0)) for k in ks]) or ks[0].id
    k = get(kid)
    sp = {"fmt": FORMAT, "kind": kid, "made": k.version, **DEFAULTS, "seed": int(seed)}
    order = sorted(k.fields, key=lambda f: held(f.id) is None)              # what is held first: the others fit round it
    for f in order:
        ok = [(o.id, o.weight or (1e-6 if held(f.id) else 0)) for o in f.options if o.id in allowed(f.id, f.ids()) and not why_not(sp, f.id, o.id)]
        sp[f.id] = pick(seed, f.id, ok) or next((o.id for o in f.options if not why_not(sp, f.id, o.id)), f.options[0].id)
    sp = {**{f.id: sp[f.id] for f in k.fields}, **sp}
    sp["paint"] = paint.random_paint(seed, sp, held("scheme"), held("colours"), held("kit"))
    d = held("dirt")
    sp["dirt"] = float(d[0]) if d else round(.05 + .75 * draw(seed, "dirt") ** 1.8, 2)
    st = held("state")
    sp["state"] = st[0] if st else "AUTO"
    if k.plates:
        sp["plate"] = paint.plate_text(seed)
    return _fit(sp, tuple(n for n in hold if k.field(n)))
