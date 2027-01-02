"""The kinds of railway bridge, one file each (task 0904i): ``KIND`` = its row (``rail_work_row.Kind``: spans, ages, countries, words) and ``build(m, s, at, under,
ground)`` = its shape; what it has beyond that it may say too, everything has a usual answer in ``rail_works.Site``:

- ``beam(s, span)`` m its carrying part is high · ``under(s, span)`` m its lowest edge lies under the rails' tops · ``beside(s)`` m from the outermost track to its edge
- ``supports(s)`` where it rests, when it is not simply every ``span`` m · ``soffit(s, u, at)`` its lowest edge at ``u`` where that differs (an arch)
- ``piers`` / ``ends`` = True: it draws its own · ``hangers(s, at)`` [(u, m over the rails)] where an overhead line can hang from it (``posts="roof"``)
- ``cannot(s, at)`` a sentence when it cannot be built there.

**A new kind** = a file here, its name in ``ORDER``, a picture (``tools/make_rail_work_pictures.py``). The files import the shapes at their top and those import
``rail_works``: nothing of ``rail_work_kinds`` may be used while modules load."""

from __future__ import annotations

import importlib

ORDER = ("concrete", "beams", "girder", "half_through", "truss", "warren", "bow", "steel_arch", "concrete_arch", "stone_arch", "brick_arch", "viaduct", "stayed", "lift",
         "swing", "trestle", "culvert", "whipple", "howe", "lattice", "camel", "k_frame")


def load() -> dict:
    return {i: importlib.import_module(f"{__name__}.{i}") for i in ORDER}
