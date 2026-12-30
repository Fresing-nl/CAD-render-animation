"""The yard: what takes a boat or ship out of the water and back (task 0900a; no Blender). ``tasks/0900/YARD-API.md``.

    from fresing_render.core import shipyard as Y
    boat = Y.Boat(points, triangles, z=0.0)                   # or Y.Boat.numbers(80, 14, 4.5, 2600)
    m = Y.make("ship_lift", boat, quay=2.5)                   # sizes, hoists, blocks: worked out from her
    m.boat_at({"platform": -9})                               # where she is then, and whether she floats

A kind = a file here with a line ``KINDS =`` (found by itself)."""
from __future__ import annotations

import importlib
import math
import os
import re

from ..vehicles.kit import at_level
from . import spec
from .kit import Bench
from .spec import Control, Field, Kind, Model, Motion, Rest, Rope, YardError                   # noqa: F401
from .under import Boat, Keel                                                          # noqa: F401

_HERE, _LINE, _ALL = os.path.dirname(os.path.abspath(__file__)), re.compile(r"^KINDS\s*[:=]", re.M), {}


def found() -> list:
    out = []
    for e in sorted(os.listdir(_HERE)):
        if e.endswith(".py") and not e.startswith("_"):
            with open(os.path.join(_HERE, e), encoding="utf-8") as f:
                if _LINE.search(f.read()):
                    out.append(e[:-3])
    return out


for _name in found():
    for _k in importlib.import_module(f"{__name__}.{_name}").KINDS:
        if _k.id in _ALL:
            raise ValueError(f"two yard kinds are called '{_k.id}'")
        _ALL[_k.id] = _k


def kinds(group: str = "") -> list:
    return [k for k in _ALL.values() if not group or k.group == group]


def get(kind: str) -> Kind:
    if kind not in _ALL:
        raise YardError(f"There is no “{kind}” in the yard.")
    return _ALL[kind]


def new(kind: str, **choices) -> dict:
    """The text of one: its kind and what was chosen; everything else is worked out from the boat."""
    k, out = get(kind), {"kind": kind}
    for f in (*k.fields, spec.QUAY, spec.GROUND):
        out[f.id] = f.options[0][0] if f.options else f.start
    for n, v in choices.items():
        f = k.field(n)
        if f is None:
            raise YardError(f"{k.title} has no choice “{n}”.")
        if why := f.problem(v):
            raise YardError(why)
        out[n] = v
    return out


def why_not(kind: str, boat: Boat) -> str:
    """Why this boat does not go on it, in one sentence; "" = she does."""
    k = get(kind)
    if boat.weight > k.most:
        return f"{k.title}: she weighs {boat.weight:,.0f} t, it is made for {k.most:,g} t at most."
    if boat.length > k.longest:
        return f"{k.title}: she is {boat.length:.0f} m long, it is made for {k.longest:.0f} m at most."
    if boat.length < k.shortest:
        return f"{k.title}: it is made for ships from {k.shortest:.0f} m; she is {boat.length:.1f} m long."
    if boat.fin and not k.fin:
        return f"{k.title}: she stands on a short, deep keel, and it needs a long or flat bottom."
    if k.flat and max(boat.flat(boat.mid + f * boat.length) for f in (-.1, 0, .1)) < k.flat * boat.beam / 2:
        return f"{k.title}: it needs a flat bottom, and hers is not."
    return ""


def fitting(boat: Boat) -> list:
    """The kinds she goes on, those nearest her size first."""
    ok = [k for k in _ALL.values() if not why_not(k.id, boat)]
    return sorted(ok, key=lambda k: math.log(k.most / max(boat.weight, 1e-3)) + math.log(k.longest / boat.length))


def _plain(v):
    return tuple(_plain(q) for q in v) if isinstance(v, tuple) else v if isinstance(v, (int, str)) else round(float(v), 2)


def make(kind, boat: Boat, level: str = "near", **choices) -> Model:
    """The model. ``kind`` = an id, or a text of ``new``; ``level`` = "near" or "light"."""
    s = dict(kind) if isinstance(kind, dict) else new(kind, **choices)
    if isinstance(kind, dict):
        s = new(s.pop("kind"), **{**s, **choices})
    if why := why_not(s["kind"], boat):
        raise YardError(why)
    if s["quay"] is None:
        q = get(s["kind"]).quay
        s["quay"] = round(q(boat, s) if callable(q) else q, 2)
    b = Bench(-s["quay"], s["ground"] == "on")
    with at_level(level):
        get(s["kind"]).make(b, boat, s)
    b.done()
    if not b.ground:
        b.places = [p for p in b.places if p[1] != "ground"]
        used = {p[0] for p in b.places}
        b.pieces = {k: v for k, v in b.pieces.items() if k in used}
    b.facts = {k: _plain(v) for k, v in b.facts.items()}
    r = 12000.0 if boat.length > 40 else 3000.0
    m = Model(b.pieces, b.places, b.controls, b.motions, b.ropes, b.rest, b.water, [[(-r, -r), (r, -r), (r, r), (-r, r)], *b.dry] if b.wet else [], b.notes, b.facts, boat, s, b.grown, b.berths, b.people, b.rides, sorted(set(b.holds)), frozenset(b.gear), tuple(b.inside))
    return m
