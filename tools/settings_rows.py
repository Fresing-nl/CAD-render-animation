"""Task 0585f: every row the Fresing Settings window draws, tab by tab, as plain text – the proof that a re-cut of
``prefs.py`` / ``ui_settings.py`` into sections draws the same rows.

Run with the venv's bpy (no window):  ~/venv/bin/python tools/settings_rows.py <out.txt> [--repo <path>]
The recorder stands in for Blender's ``UILayout``: every call (label, prop, operator, row, box …), every attribute set
on a layout (active, enabled, alert, scale_y …) and on an operator's properties (``.tab = "locations"``) is one line,
indented by nesting. The home folder and the version are written as ``~`` and ``<version>``; the settings file and the usage file are fixed temporary files.
Every folder of Settings > Locations reads as reachable (the answer of the helper threads depends on the machine and
on timing: a missing default folder read "– one cannot be reached" on one machine and not on another).
Task 0585f kept the dump of main in its history (commit "the Settings row dump from main"); a later move of rows: write it
before and after and compare (``diff``).
"""

from __future__ import annotations

import os
import sys
import tempfile


def _fmt(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return repr(v)
    if isinstance(v, (tuple, list)):
        return "(" + ", ".join(_fmt(x) for x in v) + ")"
    name = type(v).__name__
    if name == "FRESING_AP_prefs":
        return "<prefs>"
    return f"<{name}>"


CONTAINERS = {"row", "column", "box", "split", "grid_flow", "column_flow", "menu_pie"}


class Rec:
    def __init__(self, out, depth=0, kind="layout"):
        object.__setattr__(self, "_out", out)
        object.__setattr__(self, "_d", depth)
        object.__setattr__(self, "_kind", kind)

    def _line(self, text):
        self._out.append("  " * self._d + text)

    def __setattr__(self, name, value):
        self._line(f".{name} = {_fmt(value)}")

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)

        def call(*a, **k):
            args = [_fmt(x) for x in a] + [f"{key}={_fmt(val)}" for key, val in sorted(k.items())]
            self._line(f"{name}({', '.join(args)})")
            if name in CONTAINERS:
                return Rec(self._out, self._d + 1)
            if name == "panel":
                return Rec(self._out, self._d + 1, "header"), Rec(self._out, self._d + 1, "body")
            if name in ("panel_prop",):
                return Rec(self._out, self._d + 1, "header"), Rec(self._out, self._d + 1, "body")
            return Rec(self._out, self._d + 1, "result")
        return call

    def __iter__(self):
        return iter((self, self))

    def __bool__(self):
        return True


def dump(repo: str) -> str:
    sys.path.insert(0, repo)
    d = tempfile.mkdtemp(prefix="fr_rows_")
    os.environ["FRESING_SETTINGS_FILE"] = os.path.join(d, "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = os.path.join(d, "fresing_usage.json")
    import bpy
    import fresing_render
    fresing_render.register()
    from fresing_render.blender import prefs, ui_settings
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    from fresing_render.blender import locations
    locations.REACH.state = lambda path: True     # machine-free (see the docstring)
    out = []
    keys = [t[0] for t in ui_settings.TABS]
    out.append("TABS " + " | ".join(f"{t[0]}:{t[1]}:{t[2]}" for t in ui_settings.TABS))
    out.append("== tab row")
    ui_settings.draw_tab_row(Rec(out, 1), bpy.context, "general")
    for key in keys:
        out.append(f"== {key}")
        try:
            ui_settings.tab(key)[3](Rec(out, 1), bpy.context)
        except Exception as exc:  # noqa: BLE001
            out.append(f"  !! {type(exc).__name__}: {exc}")
    # the preferences' names and kinds (settings_store's spec: the kept file's keys)
    from fresing_render.blender import settings_store
    out.append("== settings file keys")
    for name, kind in sorted(settings_store.spec().items()):
        out.append(f"  {name}: {kind.type} {kind.default!r}")
    fresing_render.unregister()
    text = "\n".join(out) + "\n"
    # machine-free: the home folder and the version (a stored dump must read the same on GitHub)
    return text.replace(os.path.expanduser("~"), "~").replace(fresing_render.__version__, "<version>")


if __name__ == "__main__":
    repo = os.getcwd()
    if "--repo" in sys.argv:
        repo = sys.argv[sys.argv.index("--repo") + 1]
    text = dump(os.path.abspath(repo))
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        f.write(text)
    print(sys.argv[1], text.count("\n"), "lines")
