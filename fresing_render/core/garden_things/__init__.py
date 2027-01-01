"""Things for gardens, made in code (task 1015c; no Blender): sheds and garages, toys, bikes, furniture, what nobody shows.

One file a family with a line ``THINGS = (…)``: found by itself. The yard has its own Thing and mesh readers.
How a thing is asked for: ``tasks/1015/THINGS-API.md``; how one is drawn: ``base.py``."""
from __future__ import annotations

import difflib
import functools
import importlib
import pkgutil

from . import base
from .base import COLOURS, LEVELS, LIMITS, LOOKS, Info, Thing, rgb  # noqa: F401  (what callers use)

FOLDERS = ("garden_things", "street_things", "land_things")


@functools.lru_cache(maxsize=None)
def things(folder: str | None = None) -> dict:
    """One shelf or all compatible shelves. Yard things have a separate mesh reader."""
    if folder is None:
        out = {}
        for name in FOLDERS:
            for key, thing in things(name).items():
                if key in out:
                    raise ValueError(f"two things are called {key!r}")
                out[key] = thing
        return out
    if folder not in FOLDERS:
        raise KeyError(folder)
    package = importlib.import_module(f"{__package__.rpartition('.')[0]}.{folder}")
    out = {}
    for name in sorted(m.name for m in pkgutil.iter_modules(package.__path__) if m.name != "base"):
        family = importlib.import_module(f"{package.__name__}.{name}")
        for t in getattr(family, "THINGS", ()):
            if t.id in out:
                raise ValueError(f"two things are called {t.id!r}")
            out[t.id] = t
    return out


def families() -> dict:
    """{file: [ids]}."""
    out = {}
    for t in things().values():
        out.setdefault(t.draw.__module__.rpartition(".")[2], []).append(t.id)
    return out


def ask(thing: str, size=None, colour="", wear=0.2, number=0, **choices) -> dict:
    """A thing as plain data. ``KeyError``: no such thing; ``ValueError``: no such choice, or one that does not go."""
    return base.ask(things()[thing], size, colour, wear, number, **choices)


def again(a: dict, **other) -> dict:
    """The same ask with something else about it."""
    q = {k: v for k, v in a.items() if k != "thing"} | other
    return base.ask(things()[a["thing"]], exact="size" not in other, **q)


def info(a: dict) -> Info:
    return base.info(things()[a["thing"]], a)


def shape_key(a: dict) -> str:
    return base.shape_key(things()[a["thing"]], a)


def colour_of(a: dict) -> tuple:
    """Its colour in linear numbers: the one asked for, else one of the thing's usual ones by its number."""
    usual = things()[a["thing"]].colours
    usual = usual(a) if callable(usual) else usual
    return rgb(a["colour"] or usual[(a["number"] * 7919 // 13) % len(usual)])


def draw(a: dict, level: str = "near") -> dict:
    """Its shape as arrays: V, N, T, mat (per triangle, into ``names``), and per point g, edge, tone."""
    return base.draw(things()[a["thing"]], a, level)


def nearest(word: str) -> str:
    """The id closest to a word: what to put when a list asks for a thing that is not there."""
    ids = list(things())
    w = str(word).lower().replace(" ", "_").replace("-", "_")
    if w in ids:
        return w
    parts = [q.removesuffix("s") for q in w.split("_") if q not in ("garden", "old", "the", "a")] or [w]
    by_last = [i for i in ids if parts[-1] in (q.removesuffix("s") for q in i.split("_"))]
    whole = by_last or [i for i in ids if set(i.split("_")) & set(parts)]
    return (difflib.get_close_matches("_".join(parts), whole or ids, 1, 0) or ids)[0]
