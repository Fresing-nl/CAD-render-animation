"""Ships and boats made in code (task 0837c1): one boat from its choices. No Blender; ``blender/boats.py`` puts them in the scene.

- ``spec.py``   the text of choices, what fits together, random from a number (the words of ``core/vehicles``)
- ``hull.py``   a hull from its long lines (keel, chine, sheer), one closed body that ``core/hull_read.Hull`` can weigh
- ``cabin.py``  houses: walls between outlines, windows and doors cut through them
- ``fit.py``    what stands on a boat: rails, fenders, bollards, masts, radars, rafts, cranes, engines, propellers
- ``looks.py``  the materials' keys
- ``bake.py``   a shape as plain arrays
- one file per family of kinds with the choices they have: ``crew.py``, ``small.py`` …
- ``designs/``  one file per design = the whole look of one boat

**A new kind is a line** ``KINDS = (Kind(...),)`` in a file of this package, **a new design a line** ``DESIGN = Design(...)`` in a file of
its own in ``designs/``; both are found by name. How to write one: ``tasks/0837/BOAT-API.md``.
"""
from __future__ import annotations

import importlib
import os
import re

from . import spec                                                                   # noqa: F401
from .spec import (change, change_said, design, design_of, designs_of, fields, floats, get, kinds, listed, new, options, problems, random_spec, read,  # noqa: F401
                   title, value, why_not, write)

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
        raise ValueError(f"boat design '{_d.id}' stands in designs/{_name}.py: the file's name is the design's id")
    spec.register_design(_d)
