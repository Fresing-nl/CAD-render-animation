"""PROTOTYPE 0549 (findings only, never merged): an own mode made from an existing one – no Blender.

A **mode** = a base (Light, Dark, or a company's mode) + up to seven colours the user changed (``KEYS``). Every one of
Blender's ~570 theme fields belongs to one of those seven groups or to none (``group_of``); a changed colour moves its
whole group by the same lightness step (greys stay grey, tints keep their hue), the rest stays as the base has it. The
app colour and the highlight colour are 0477a's, worked out as today (``colours.shades``) – but against the mode's own
ground.

``check`` = the safe way back: the pairs that must read (text on panel, text on buttons, text in the 3D view, hints)
with WCAG numbers; a mode with a red line cannot be kept without "Keep anyway".

The same shape as 0536a's unit presets (``core/units.Preset``: name, level builtin / company / department / mine,
``to_dict`` with a format number, ``from_dict`` never raises), so the app has one way of doing presets.

    python3 tasks/0549/modes_proto.py <theme.json>     # prints the built-in modes and two own modes, with checks
"""
from __future__ import annotations

import colorsys
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    "colours", os.path.join(HERE, "..", "..", "fresing_render", "core", "colours.py"))
C = importlib.util.module_from_spec(_spec)
sys.modules["colours"] = C
_spec.loader.exec_module(C)

FORMAT = 1
# the short list the user sees (owner 6 Dec: "make one from the basis of an existing mode"); key, title, anchor field
KEYS = (
    ("ground", "Background of the editors", "properties.space.back"),
    ("panels", "Side panel", "regions.sidebars.back"),
    ("text", "Text", "user_interface.wcol_regular.text"),
    ("buttons", "Buttons", "user_interface.wcol_regular.inner"),
    ("view3d", "3D view background", "view_3d.space.gradients.gradient"),
    ("app", "App colour", None),            # 0477a's app colour: the accent fields (app_colour.FIELDS)
    ("highlight", "Highlight colour", None),  # 0477a's highlight colour: not a theme field, the app's own drawing
)
TITLES = {k: t for k, t, _a in KEYS}
ANCHOR = {k: a for k, _t, a in KEYS if a}
ACCENT_FIELDS = {   # app_colour.FIELDS (main, 6 Dec 2026)
    "user_interface.wcol_regular.inner_sel", "user_interface.wcol_tool.inner_sel",
    "user_interface.wcol_toolbar_item.inner_sel", "user_interface.wcol_radio.inner_sel",
    "user_interface.wcol_option.inner_sel", "user_interface.wcol_toggle.inner_sel", "user_interface.wcol_num.item",
    "user_interface.wcol_numslider.item", "user_interface.wcol_menu.inner_sel", "user_interface.wcol_menu_back.inner_sel",
    "user_interface.wcol_pie_menu.inner_sel", "user_interface.wcol_tooltip.inner_sel",
    "user_interface.wcol_menu_item.inner_sel", "user_interface.wcol_progress.inner_sel",
    "user_interface.wcol_progress.item", "user_interface.wcol_list_item.inner_sel", "user_interface.panel_active",
    "common.anim.playhead", "file_browser.selected_file", "properties.match", "preferences.match"}


def group_of(path: str) -> str | None:
    """Which of the seven colours a theme field follows (None: it stays as the base has it)."""
    last = path.rsplit(".", 1)[-1]
    if path in ACCENT_FIELDS:
        return "app"
    if path.startswith("view_3d.space.gradients."):
        return "view3d"
    if path in ("regions.sidebars.back", "regions.sidebars.tab_back", "user_interface.panel_back",
                "user_interface.panel_header"):
        return "panels"
    if path.startswith("user_interface.wcol_") and last in ("inner", "outline"):
        return "buttons"
    if last in ("text", "title", "panel_text", "panel_title", "header_text") and "_sel" not in last:
        return "text"
    if (".space." in path and last in ("back", "header")) or path.startswith("regions.") and last.endswith("back") \
            or last == "editor_border":
        return "ground"
    return None


class Mode:
    """A mode: ``base`` the name of the mode it was made from, ``changed`` {key: "#RRGGBB"}, ``level`` builtin /
    company / department / mine."""

    __slots__ = ("name", "level", "base", "changed")

    def __init__(self, name: str, level: str = "mine", base: str = "Dark", changed: dict | None = None):
        self.name, self.level, self.base = name, level, base
        self.changed = {k: C.hexc(v) for k, v in (changed or {}).items() if k in TITLES}

    def to_dict(self) -> dict:
        return {"format": FORMAT, "kind": "fresing-mode", "name": self.name, "level": self.level, "base": self.base,
                "changed": dict(self.changed)}

    def copy(self, name: str, level: str = "mine") -> "Mode":
        return Mode(name, level, self.base, self.changed)


def from_dict(data) -> tuple[Mode | None, list]:
    """A mode read back (settings file, set-up file, a mode file from a colleague) and plain-word notes; never raises."""
    notes = []
    if not isinstance(data, dict) or data.get("kind") != "fresing-mode":
        return None, ["Not a Fresing mode file"]
    if int(data.get("format", 0) or 0) > FORMAT:
        notes.append("Made by a newer Fresing Render: colours it does not know are left out")
    changed = {}
    for k, v in (data.get("changed") or {}).items():
        try:
            if k in TITLES:
                changed[k] = C.hexc(C.rgb(v))
            else:
                notes.append(f"'{k}' is not a colour of a mode: left out")
        except (TypeError, ValueError):
            notes.append(f"'{k}': {v!r} is not a colour: left out")
    base = data.get("base") if data.get("base") in ("Light", "Dark") else "Dark"
    return Mode(str(data.get("name") or "My mode")[:60], "mine", base, changed), notes


def _shift(c, dl: float) -> str:
    r, g, b = (x / 255 for x in C.rgb(c))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return C.hexc([v * 255 for v in colorsys.hls_to_rgb(h, max(0.0, min(1.0, l + dl)), s)])


def _l(c) -> float:
    return colorsys.rgb_to_hls(*(x / 255 for x in C.rgb(c)))[1]


def theme_of(mode: Mode, bases: dict) -> dict:
    """{field path: "#RRGGBB"} – every field of the base theme, the changed groups moved by their colour's step."""
    base = bases[mode.base]
    out = dict(base)
    steps = {k: _l(mode.changed[k]) - _l(base[ANCHOR[k]]) for k in mode.changed if k in ANCHOR}
    for path, v in base.items():
        g = group_of(path)
        if g in steps:
            out[path] = _shift(v, steps[g])
        if g in mode.changed and path == ANCHOR.get(g):
            out[path] = mode.changed[g]
    if "app" in mode.changed:
        fill = C.shades(mode.changed["app"]).fill
        for path in ACCENT_FIELDS:
            if path in out:
                out[path] = fill
    return out


PAIRS = (   # what must read: text, ground, need, words
    ("user_interface.wcol_regular.text", "user_interface.wcol_regular.inner", 4.5, "Text on buttons"),
    ("user_interface.panel_text", "regions.sidebars.back", 4.5, "Text in the side panel"),
    ("user_interface.wcol_menu_back.text", "user_interface.wcol_menu_back.inner", 4.5, "Text in menus"),
    ("view_3d.space.text", "view_3d.space.gradients.gradient", 3.0, "Text in the 3D view"),
)


def check(theme: dict) -> list:
    """[(words, ratio, need, ok)] – a red line for every pair below its need; the hint (grey) text is Blender's text
    at half strength on the panel: it must reach 3 : 1."""
    out = []
    for t, g, need, words in PAIRS:
        r = C.contrast(theme[t], theme[g])
        out.append((words, round(r, 1), need, r >= need))
    hint = C.mix(theme["user_interface.panel_text"], theme["regions.sidebars.back"], 0.5)
    r = C.contrast(hint, theme["regions.sidebars.back"])
    out.append(("Grey hints in the side panel", round(r, 1), 3.0, r >= 3.0))
    return out


def bases_from_probe(path: str) -> dict:
    d = json.load(open(path))
    hx = {k: {p: C.hexc([round(x * 255) for x in v[:3]]) for p, v in d[k].items()} for k in ("dark", "light")}
    return {"Dark": hx["dark"], "Light": hx["light"]}


def main():
    bases = bases_from_probe(sys.argv[1])
    counts = {}
    for p in bases["Dark"]:
        counts[group_of(p) or "stays"] = counts.get(group_of(p) or "stays", 0) + 1
    print("fields per colour:", json.dumps(counts))
    modes = [Mode("Dark", "builtin", "Dark"), Mode("Light", "builtin", "Light"),
             Mode("Fresing Light (proposal)", "builtin", "Light", {"text": "#000000", "panels": "#C4C4C4"}),
             Mode("Soft light (from Light)", "mine", "Light", {"panels": "#D6D3CC", "view3d": "#8A8A8A"}),
             Mode("Mid grey (from Light, too grey)", "mine", "Light",
                  {"panels": "#727272", "buttons": "#989898", "ground": "#727272"}),
             Mode("Mid grey, fixed", "mine", "Light",
                  {"panels": "#727272", "buttons": "#989898", "ground": "#727272", "text": "#000000"})]
    for m in modes:
        th = theme_of(m, bases)
        lines = check(th)
        bad = [x for x in lines if not x[3]]
        print(f"\n{m.name}: {len(bad)} red line(s)")
        for words, r, need, ok in lines:
            print(f"  {'ok ' if ok else 'RED'} {words}: {r} (need {need})")


if __name__ == "__main__":
    main()
