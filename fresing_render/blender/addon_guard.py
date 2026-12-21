"""Task 0783: the start-up line and the Client view's refusal while a code add-on is on (rules: ``core/addon_guard``).

The check is cheap (one table of the computer's listening ports) and runs after the start (and once more a little
later, for a server an add-on starts by itself), after a project is opened, and when the Client view is asked for. A
draw reads what was found; it looks again only when the list of add-ons that are on has changed.

``OWN_PORTS``: a port the app itself opens (the AI link, task 0781) is put here with ``own_port`` and is not a finding.
A project that opens already in the Client view stays locked (unlocking it would be worse); the line shows.
"""

from __future__ import annotations

import os
import sys

import addon_utils
import bpy
from bpy.app.handlers import persistent

from ..core import addon_guard as C

OWN_PORTS: set = set()
FOUND = {"text": "", "addons": None}
CHECKS = [0]                                     # tests


def own_port(port: int, on: bool = True) -> None:
    """The app's own listening port (task 0781): never reported."""
    (OWN_PORTS.add if on else OWN_PORTS.discard)(port)


def _enabled() -> tuple:
    return tuple(sorted(bpy.context.preferences.addons.keys()))


def _name_of(module: str) -> str:
    mod = sys.modules.get(module)
    try:
        return addon_utils.module_bl_info(mod).get("name") or module if mod is not None else module
    except Exception:  # noqa: BLE001
        return module


def _others() -> list:
    """The add-ons that are on and are neither the app's own nor Blender's own: (module, name)."""
    system = os.path.normcase(bpy.utils.system_resource("SCRIPTS") or "")
    own = __package__.rsplit(".", 1)[0]          # bl_ext.<repo>.fresing_render
    out = []
    for module in _enabled():
        if module == own or module.rsplit(".", 1)[-1] == "fresing_render":
            continue
        path = os.path.normcase(getattr(sys.modules.get(module), "__file__", "") or "")
        if system and path.startswith(system):
            continue
        out.append((module, _name_of(module)))
    return out


def check() -> str:
    """Look now. Returns what is on in one short line, "" when nothing is."""
    CHECKS[0] += 1
    try:
        others = _others()
        lab = [name for module, name in others if C.is_lab(module, name)]
        ports = C.listening_ports() - OWN_PORTS
        FOUND["text"] = C.what(lab, ports, [name for _m, name in others])
        FOUND["addons"] = _enabled()
    except Exception as exc:  # noqa: BLE001 - never stop the app over it
        print("Fresing Render (add-ons): check:", exc)
    return FOUND["text"]


def line() -> str:
    """The start-up line for the left panel ("" when nothing was found)."""
    if FOUND["text"] and FOUND["addons"] != _enabled():
        check()
    return C.warning(FOUND["text"]) if FOUND["text"] else ""


def refusal() -> str:
    """Why the Client view must not open now ("" = it may). Looks again: a server can be started at any time."""
    found = check()
    return C.refusal(found) if found else ""


def _tick():
    before = FOUND["text"]
    check()
    if FOUND["text"] != before:
        if FOUND["text"]:
            print("Fresing Render:", C.warning(FOUND["text"]))
        for win in bpy.context.window_manager.windows:
            for area in win.screen.areas:
                area.tag_redraw()
    return None


def _later() -> None:
    for delay in (2.0, 20.0):
        bpy.app.timers.register(lambda: _tick(), first_interval=delay, persistent=True)


@persistent
def _on_load(*_args) -> None:
    if not bpy.app.background:
        bpy.app.timers.register(lambda: _tick(), first_interval=1.0)


def register() -> None:
    if bpy.app.background:                        # renders and builds in the background: nobody reads a line
        return
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    _later()


def unregister() -> None:
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
