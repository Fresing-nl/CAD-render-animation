"""The plain materials of a vehicle as numbers (task 0836b), one file per task that brought some (task 0915).

**A new look is a line** ``LOOKS = {"name": (colour, roughness, metal, coat, how much of the dirt it takes)}`` in a file of this folder, found by
name; nothing else is changed. The file may also say

- ``GRAIN = {"name": (scale, strength, depth, detail)}``: a surface that is not smooth
- ``OWN = {"name": "cf"}``: painted in a colour of its own when the vehicle has one (cf the frame, cw the wheels, ce the body's edges)
- ``UNDER = ("name",)``: it lies under the vehicle and takes the frame's wear
- ``GLASS = {"name": colour}``: a clear one
- ``COLOURED = ("name",)``: in the vehicle's own paint, as "body" is (a weld on it, steel that goes bare)
- ``EMIT = {"name": strength}``: it shines by itself.

A name stands in one file: use the look that is there. Two files that say different numbers for one name are refused, with both files' names.
"""
from __future__ import annotations

import importlib
import os

GLASS = {"glass": (.52, .58, .55), "clear": (.96, .97, .98), "smoke": (.10, .11, .12), "pane": (.88, .92, .90)}
PAINTED = ("body", "tarp", "plate", "rubber", "mirror", "number", "marking")                # drawn in a way of their own (``blender/vehicles.material``)
PLAIN: dict = {}
GRAIN: dict = {}
OWN: dict = {}
UNDER: tuple = ("rubber",)
COLOURED: tuple = ("body",)
EMIT: dict = {}
FROM: dict = {}                                                        # look -> the file that brought it


def files() -> list:
    return [f[:-3] for f in sorted(os.listdir(os.path.dirname(os.path.abspath(__file__)))) if f.endswith(".py") and not f.startswith("_")]


def take(name: str, mod) -> None:
    """The looks of one file."""
    global UNDER, COLOURED
    for d, more in ((PLAIN, getattr(mod, "LOOKS", {})), (GLASS, getattr(mod, "GLASS", {}))):
        for k, v in more.items():
            if k in PAINTED or k in (GLASS if d is PLAIN else PLAIN) or d.get(k, v) != v:
                raise ValueError(f"the look '{k}' stands in looks/{name}.py and in looks/{FROM.get(k, '__init__')}.py, and they are not the same")
            d[k] = v
            FROM.setdefault(k, name)
    GRAIN.update(getattr(mod, "GRAIN", {}))
    OWN.update(getattr(mod, "OWN", {}))
    UNDER = (*UNDER, *getattr(mod, "UNDER", ()))
    COLOURED = (*COLOURED, *getattr(mod, "COLOURED", ()))
    EMIT.update(getattr(mod, "EMIT", {}))


for _name in files():
    take(_name, importlib.import_module(f"{__name__}.{_name}"))
SPECIAL = (*PAINTED, *GLASS)
KEYS = (*SPECIAL, *PLAIN)                                              # (a kept shape says the names of its looks: their order here is free)


def row(key: str) -> tuple:
    """Everything that makes this look, to tell whether it has changed."""
    return PLAIN.get(key) or GLASS.get(key), GRAIN.get(key), OWN.get(key), key in UNDER, *((key in COLOURED, EMIT.get(key)) if key in EMIT or key in COLOURED[1:] else ())
