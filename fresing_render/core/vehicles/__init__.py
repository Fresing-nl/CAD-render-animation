"""Vehicles made in code (task 0836b): one vehicle from its choices. No Blender; ``blender/vehicles.py`` puts them in the scene.

- ``spec.py``   the text of choices, what fits together, the legal sizes, random from a number
- ``paint.py``  schemes, colours as seen on the road, invented number plates
- ``kit.py`` ``parts.py`` ``wheels.py``  the shapes' tools: a smooth skin that outlines are cut through, lamps, mirrors, seats, tyres
- ``far.py``    the far shape: at most 300 triangles and a small picture
- ``bake.py``   a shape as plain arrays, kept on disk
- one file per family of kinds, with the choices they have: ``vans.py``, ``trucks.py`` …
- ``designs/``  one file per design = the whole look of one vehicle: what a kind's choices are made with

**A new kind is a line** ``KINDS = (Kind(...),)`` in a file of this package, **a new design a line** ``DESIGN = Design(...)`` in a file of its
own in ``designs/``; both are found by name (like ``blender/steps``). How to write one: ``tasks/0836/VEHICLE-API.md``.
"""
from __future__ import annotations

import importlib
import os
import re

from . import paint, spec                                                            # noqa: F401
from .spec import change, design, design_of, designs_of, get, kinds, new, options, problems, random_spec, read, title, trailers, why_not, write    # noqa: F401

_LINE = {what: re.compile(rf"^{what}\s*[:=]", re.M) for what in ("KINDS", "DESIGN")}
_HERE = os.path.dirname(os.path.abspath(__file__))


def found(what: str = "KINDS", folder: str | None = None) -> list:
    """The names of the files that bring kinds, or with ``"DESIGN"`` of the designs' files, in name order."""
    folder = folder or (_HERE if what == "KINDS" else os.path.join(_HERE, "designs"))
    out = []
    for entry in sorted(os.listdir(folder)):
        if entry.endswith(".py") and not entry.startswith("_"):
            with open(os.path.join(folder, entry), encoding="utf-8") as f:
                if _LINE[what].search(f.read()):
                    out.append(entry[:-3])
    return out


for _name in found():
    for _k in importlib.import_module(f"{__name__}.{_name}").KINDS:
        spec.register(_k)
for _name in found("DESIGN"):
    _d = importlib.import_module(f"{__name__}.designs.{_name}").DESIGN
    if _d.id != _name:
        raise ValueError(f"vehicle design '{_d.id}' stands in designs/{_name}.py: the file's name is the design's id")
    spec.register_design(_d)
