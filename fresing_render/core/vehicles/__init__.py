"""Vehicles made in code (task 0836b): one vehicle from its choices. No Blender; ``blender/vehicles.py`` puts them in the scene.

- ``spec.py``   the text of choices, what fits together, the legal sizes, random from a number
- ``paint.py``  schemes, colours as seen on the road, invented number plates
- ``kit.py`` ``parts.py`` ``wheels.py``  the shapes' tools: a smooth skin that outlines are cut through, lamps, mirrors, seats, tyres
- ``far.py``    the far shape: at most 300 triangles and a small picture
- ``bake.py``   a shape as plain arrays, kept on disk
- one file per family of kinds, with the choices they have: ``vans.py``, ``trucks.py`` …
- ``modular.py`` vehicles put together from modules, ``assembly.py`` their shapes in their places. **One family of them** (trucks, vans, trailers, buses,
  machines, trains) is a file ``<family>_frame.py``: what its modules say, its ``SHELF`` = the folders they stand in; ``<family>_space.py`` = where they go.
  Its first lines name its folders and its note (``tasks/…/…-API.md``)
- ``looks/``    the plain materials, one file per task that brought some
- ``heavy_kinds/``  heavy machines of their own build, a file each: kinds and designs (``tasks/0889/CARRIER-API.md``, ``STRADDLE-API.md``)
- ``designs/``  one file per design = the whole look of one vehicle: what a kind's choices are made with

**A new kind is a line** ``KINDS = (Kind(...),)`` in a file of this package, **a new design a line** ``DESIGN = Design(...)`` in a file of its
own in ``designs/``; both are found by name (like ``blender/steps``). How to write one: ``tasks/0836/VEHICLE-API.md``.
"""
from __future__ import annotations

import importlib
import os
import re

from . import paint, spec
from .spec import Field, Number, Several, change, change_said, design, design_of, designs_of, entry, field_of, fields, get, kinds, listed, new, options, problems, random_spec, read, title, trailers, value, version_now, why_not, write    # noqa: F401

_LINE = {what: re.compile(rf"^{what}\s*[:=]", re.M) for what in ("KINDS", "DESIGN", "SHELF")}
_HERE = os.path.dirname(os.path.abspath(__file__))


def found(what: str = "KINDS", folder: str | None = None) -> list:
    """The names of the files that bring kinds, with ``"DESIGN"`` of the designs' files, with ``"SHELF"`` of the families' frames, in name order."""
    folder = folder or (os.path.join(_HERE, "designs") if what == "DESIGN" else _HERE)
    out = []
    for entry in sorted(os.listdir(folder)):
        if entry.endswith(".py") and not entry.startswith("_"):
            with open(os.path.join(folder, entry), encoding="utf-8") as f:
                if _LINE[what].search(f.read()):
                    out.append(entry[:-3])
    return out


for _name in found():
    _file = importlib.import_module(f"{__name__}.{_name}")
    spec.GROUPS.update(getattr(_file, "GROUP", {}))  # ``GROUP = {"boat": "Boats"}`` beside the first kinds of a new group
    for _k in _file.KINDS:
        spec.register(_k)
for _name in found("DESIGN"):
    _d = importlib.import_module(f"{__name__}.designs.{_name}").DESIGN
    if _d.id != _name:
        raise ValueError(f"vehicle design '{_d.id}' stands in designs/{_name}.py: the file's name is the design's id")
    spec.register_design(_d)
for _name in found("SHELF"):                        # the families put together from modules
    _frame = importlib.import_module(f"{__name__}.{_name}")
    _frame.SHELF.load()
    for _d in getattr(_frame, "designs", tuple)():  # a cab, a van type, a bus type … is a design of its kind
        spec.register_design(_d)
for _name in found("KINDS", os.path.join(_HERE, "heavy_kinds")):          # heavy machines of their own build (0889b, 0889e): kinds and designs in one file
    _m = importlib.import_module(f"{__name__}.heavy_kinds.{_name}")
    for _k in _m.KINDS:
        spec.register(_k)
    for _d in _m.DESIGNS:
        spec.register_design(_d)


def board(sp):
    """What stands on the walls of this vehicle's body (``body_places.Board``), None when its body takes nothing: ``change(sp, body_places=board(sp).add("door", "right"))``."""
    f = spec._framed(sp)
    return getattr(f.layout(sp), "board", None) if f else None
