"""The app's own colours from the theme in use (task 0549a – PROTOTYPE of prep 0549a): ``core/ui_colours.py``'s ground
read from Blender's theme, and the palette kept until the theme or a colour changes.

* ``ground()`` – ``core/ui_colours.Ground`` read from the 8 theme fields of ``core/ui_colours.FIELDS``. Reading them costs
  a few microseconds (measured in the prep: see ``tasks/0549a_prep/DESIGN.md``), so a drawing may ask at every draw;
  the palette behind it is worked out only when the ground or a colour changed (a key compare).
* ``palette()`` – ``core/ui_colours.palette`` for the ground in use, the app colour and the highlight colour
  (``app_colour``). Without a theme (Blender as a module in a background run) the ground is ``DARK``.
* ``changed()`` – drop the kept palette (``app_colour.apply`` calls it; M2's mode switch will).
"""

from __future__ import annotations

import bpy

from ..core import colours as C
from ..core import ui_colours as U

_S: dict = {"key": None, "palette": None}


def _theme_owner(path: str):
    obj = bpy.context.preferences.themes[0]
    for part in path.split("."):
        obj = getattr(obj, part)
    return obj


def read() -> U.Ground:
    """The ground from the theme in use; ``DARK`` for a field that cannot be read."""
    vals = {}
    for name, (path, fld) in U.FIELDS.items():
        try:
            vals[name] = C.hexc(C.rgb(tuple(getattr(_theme_owner(path), fld))[:3]))
        except Exception:  # noqa: BLE001 - another Blender, no preferences: the dark theme's value
            vals[name] = getattr(U.DARK, name)
    return U.Ground(**vals)


def ground() -> U.Ground:
    return read()


def _colours() -> tuple:
    try:
        from . import app_colour
        return app_colour.app(), app_colour.highlight_hex()
    except Exception:  # noqa: BLE001
        return C.DEFAULT, C.DEFAULT


def palette() -> U.Palette:
    """The palette in use – worked out again only when the theme's ground or a colour changed."""
    g = read()
    a, h = _colours()
    key = (g, a, h)
    if key != _S["key"]:
        _S["key"] = key
        _S["palette"] = U.palette(g, a, h)
    return _S["palette"]


def shades() -> C.Shades:
    """The app colour's shades on the ground in use (what ``app_colour.shades()`` becomes in M1)."""
    return palette().app


def changed() -> None:
    _S["key"] = None
    _S["palette"] = None
