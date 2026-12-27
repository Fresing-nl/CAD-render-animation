"""Big loads of our own for a transporter (task 0889d; no Blender scene): plain shapes with real sizes, made up by us.

One file per load, found by its name: ``LOAD = Load("monopile", "Monopile", sizes, tonnes, make)``. ``new(kind, **sizes)`` = its numbers, ``draw(got, level)`` = its parts: x along it,
its middle at 0, its lowest point at z = 0, metres. A size not said is the usual one; one that is out of its range is refused in a sentence."""
from __future__ import annotations

import importlib
import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Size:
    id: str
    label: str
    low: float
    high: float
    usual: float
    step: float = .1


@dataclass(frozen=True)
class Load:
    id: str
    label: str
    sizes: tuple                        # of Size, three at most
    tonnes: object                      # fn(numbers) -> what it weighs, about
    make: object                        # fn(numbers) -> kit.Part list
    order: int = 50


@lru_cache(None)
def loads() -> dict:
    here, out = os.path.dirname(os.path.abspath(__file__)), []
    for f in sorted(os.listdir(here)):
        if f.endswith(".py") and not f.startswith("_"):
            out.append(importlib.import_module(f"{__name__}.{f[:-3]}").LOAD)
    return {q.id: q for q in sorted(out, key=lambda q: (q.order, q.id))}


def new(kind: str, **sizes) -> dict:
    """{"kind", every size}. ValueError in words."""
    q = loads().get(kind)
    if q is None:
        raise ValueError(f"There is no load '{kind}'")
    out = {"kind": kind}
    for s in q.sizes:
        v = sizes.pop(s.id, None)
        v = s.usual if v is None else float(v)
        if not s.low - 1e-6 <= v <= s.high + 1e-6:
            raise ValueError(f"{q.label}, {s.label.lower()}: from {s.low:g} to {s.high:g} m, not {v:g}")
        out[s.id] = round(v, 3)
    if sizes:
        raise ValueError(f"{q.label} has no size '{sorted(sizes)[0]}'")
    return out


def tonnes(got: dict) -> float:
    return round(float(loads()[got["kind"]].tonnes(got)), 1)


def draw(got: dict, level: str = "near") -> list:
    from .. import kit
    with kit.at_level(level):
        parts = [p for p in loads()[got["kind"]].make(got) if len(p.T)]
    low = min(float(p.V[:, 2].min()) for p in parts)
    return [p.moved(t=(0, 0, -low)) for p in parts]
