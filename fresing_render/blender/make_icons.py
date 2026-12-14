"""The large icons of Make (task 0308): ``core/make_icons.py``'s drawings as Blender geometry icons.

Blender draws a geometry icon twice as large as an ordinary one, but it starts it where an ordinary 16 px icon would
start: in a button without text that is the middle, so the icon sticks out to the right (measured in 5.2.3). A button
with a text – one space is enough – puts its icon at its left edge, and a button about two icons wide then shows it
whole, in the middle. So the icon buttons get ``text=" "`` (``icon_button``).

The icons are made once at registration (``register``) and given back at ``unregister``. Where Blender cannot make
them (a background run without the icon system), every button falls back to Blender's own icon of the output.
"""

from __future__ import annotations

import bpy

from ..core import make_icons as drawings

_IDS: dict = {}


def _palette():
    """(accent, ink) of the palette in use (task 0549a: ``ui_colours``): the app colour's ``icon`` shade and the ink of
    the ground; (None, None) = the drawings' own."""
    try:
        from ..core import colours
        from . import ui_colours
        p = ui_colours.palette()
        return colours.rgb(p.app.icon), tuple(p.ink)
    except Exception:  # noqa: BLE001 - no settings yet: the drawings' own colours
        return None, None


def register(accent=None, ink=None) -> None:
    """Make the icons; ``accent`` = the detail's colour (r, g, b) 0 … 255 – task 0477a: the app colour's ``icon`` shade
    – and ``ink`` the rest (task 0549a: the ground's). ``app_colour`` makes them again when the colour or the ground
    changes (~0.1 s, once). None: the palette in use."""
    unregister()
    if accent is None or ink is None:
        pa, pi = _palette()
        accent = pa if accent is None else accent
        ink = pi if ink is None else ink
    _IDS["accent"] = tuple(accent) if accent is not None else None
    _IDS["ink"] = tuple(ink) if ink is not None else None
    for key in drawings.KEYS:
        try:
            _IDS[key] = bpy.app.icons.new_triangles((0, drawings.SIZE), *drawings.icon(key, accent, ink))
        except Exception as exc:  # noqa: BLE001 - Blender's own icons are used instead
            print(f"Fresing Render: the large Make icon '{key}' was not made:", exc)


def unregister() -> None:
    _IDS.pop("accent", None)
    _IDS.pop("ink", None)
    for icon_id in _IDS.values():
        try:
            bpy.app.icons.release(icon_id)
        except Exception:  # noqa: BLE001
            pass
    _IDS.clear()


def accent():
    """The detail colour the icons were made with ((r, g, b) 0 … 255), None = the drawings' own (tests)."""
    return _IDS.get("accent")


def remake(accent, ink=None) -> None:
    """The icons again in ``accent`` (and ``ink``) – only when they differ from what they were made with, and only
    where they were made (never in a background run)."""
    ink = tuple(ink) if ink is not None else _IDS.get("ink")
    if not _IDS or (tuple(accent) == _IDS.get("accent") and ink == _IDS.get("ink")):
        return
    register(accent, ink)


def icon_id(key: str) -> int:
    """The large icon of output ``key``; 0 when there is none."""
    return int(_IDS.get(key, 0) or 0) if key not in ("accent", "ink") else 0


def icon_button(layout, operator: str, key: str, fallback: str, text: str = "", depress: bool = False):
    """A button with the large icon of output ``key`` (its text beside it when ``text`` is given); Blender's
    ``fallback`` icon when the large one is missing. Returns the operator's properties."""
    gid = icon_id(key)
    if gid:
        return layout.operator(operator, text=text or " ", icon_value=gid, depress=depress)
    return layout.operator(operator, text=text, icon=fallback, depress=depress)
