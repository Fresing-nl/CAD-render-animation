"""Vehicles made in code (task 0836b): one vehicle from its choices. No Blender; ``blender/vehicles.py`` puts them in the scene.

- ``spec.py``   the text of choices, what fits together, the legal sizes, random from a number
- ``paint.py``  schemes, colours as seen on the road, invented number plates
- ``kit.py`` ``parts.py`` ``wheels.py``  the shapes' tools: a smooth skin that outlines are cut through, lamps, mirrors, seats, tyres
- ``far.py``    the far shape: at most 300 triangles and a small picture
- ``bake.py``   a shape as plain arrays, kept on disk
- one file per family of kinds, with the choices they have: ``vans.py``, ``trucks.py`` …
- ``modular.py`` vehicles put together from modules; trucks: ``truck_frame.py`` ``truck_space.py`` and the modules in ``cabs/`` ``chassis/`` ``bodies/`` …
  (``tasks/0883/TRUCK-API.md``)
  vans: ``van_frame.py`` ``van_space.py`` and ``van_base/`` ``van_bodies/`` ``van_fit/`` ``van_people/`` ``vans_new/`` ``vans_first/`` (``tasks/0887/VAN-API.md``)
  trailers: ``trailer_frame.py`` ``trailer_space.py`` and the modules in ``trailer_chassis/`` ``trailer_extras/``
  ``trailer_bodies/`` ``trailer_loads/`` (``tasks/0884/TRAILER-API.md``)
- buses: ``bus_frame.py`` ``bus_space.py`` and the modules in ``buses/`` (the types) ``bus_parts/`` ``bus_inside/`` (``tasks/0888/BUS-API.md``)
- rail vehicles: ``train_frame.py`` ``train_space.py``, the modules in ``trains/`` and ``trains_plain/``, a whole train ``consist.py`` (``tasks/0905/TRAIN-API.md``)
- ``designs/``  one file per design = the whole look of one vehicle: what a kind's choices are made with

**A new kind is a line** ``KINDS = (Kind(...),)`` in a file of this package, **a new design a line** ``DESIGN = Design(...)`` in a file of its
own in ``designs/``; both are found by name (like ``blender/steps``). How to write one: ``tasks/0836/VEHICLE-API.md``.
"""
from __future__ import annotations

import importlib
import os
import re

from . import bus_frame, machine_frame, paint, spec, trailer_frame, truck_frame, van_frame                              # noqa: F401
from .spec import Field, Number, Several, change, change_said, design, design_of, designs_of, entry, field_of, fields, get, kinds, listed, new, options, problems, random_spec, read, title, trailers, value, version_now, why_not, write    # noqa: F401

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
_rails = importlib.import_module(f"{__name__}.train_frame")
_rails.SHELF.load()
for _d in _rails.designs():                         # a real sort of rail vehicle is a design of its kind (task 0905a)
    spec.register_design(_d)
for _name in found("DESIGN"):
    _d = importlib.import_module(f"{__name__}.designs.{_name}").DESIGN
    if _d.id != _name:
        raise ValueError(f"vehicle design '{_d.id}' stands in designs/{_name}.py: the file's name is the design's id")
    spec.register_design(_d)
truck_frame.SHELF.load()
trailer_frame.SHELF.load()
for _d in truck_frame.designs():                    # a cab is a design of the kind "truck"
    spec.register_design(_d)
van_frame.SHELF.load()
for _d in van_frame.designs():                      # a van type is a design of the kind "van"
    spec.register_design(_d)
bus_frame.SHELF.load()
for _d in bus_frame.designs():                      # a bus type is a design of the kind "bus"
    spec.register_design(_d)
machine_frame.SHELF.load()
for _d in machine_frame.designs():                  # a machine type is a design of its kind (tasks/0891/MACHINE-API.md)
    spec.register_design(_d)
