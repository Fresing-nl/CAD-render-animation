"""The test tour's sets, one file each (task 0585d3; the framework – stops, sets, Build, Go, results – is
``blender/tour.py``).

A set's file is ``<set id>.py``: its ``@tour_set(..., order=N)`` build, its ``stop(..., order=N)`` calls and the helpers
only it uses. ``order=`` is the place in the tour (the stops were numbered 10, 20, 30 … when the file was split: a new
stop takes a free number between its neighbours; none = at the end). Helpers more than one set uses stay in
``tour.py``. ``tools/tour_versions.py`` and the readers that do not import the tour (``core/tour_files.py``) read
``tour.py`` and every file here. Import a set file only through ``tour`` (``tour.py`` loads them all at its end).
"""

import importlib
import os
import sys


def names() -> list[str]:
    """The set files' module names, in name order."""
    here = os.path.dirname(os.path.abspath(__file__))
    return sorted(f[:-3] for f in os.listdir(here) if f.endswith(".py") and not f.startswith("_"))


def load(into: dict) -> list:
    """Import every set file afresh (each registers its set and stops once per import of ``tour``), then copy what
    each defines into ``into`` – ``tour.py``'s names – so ``tour.<name>`` keeps working for the code that uses it."""
    for k in [k for k in sys.modules if k.startswith(__name__ + ".")]:
        del sys.modules[k]
    mods = [importlib.import_module(f"{__name__}.{n}") for n in names()]
    for m in mods:
        for k, v in vars(m).items():
            if not k.startswith("__") and k not in into:
                into[k] = v
    return mods
