"""STUDY 0562 (findings only, never merged): built-in modes that feel like the CAD program a user comes from – as data,
the way 0549's mode tables are planned (``tasks/0549/modes_proto.py``), plus what a CAD look needs on top of 0549's
seven colours. No Blender.

A **mode** = a base (Dark, Light, Fresing Light) + 0549's seven colours + the **additions** proposed here:

* ``view3d_top`` + ``gradient`` – the 3D view's background as Blender 5.2.3's theme holds it:
  ``view_3d.space.gradients.background_type`` SINGLE_COLOR / LINEAR / RADIAL, ``high_gradient`` (the top, LINEAR; the
  outside, RADIAL) and ``gradient`` (the bottom; the middle, RADIAL). 0549's ``view3d`` stays the bottom colour.
* ``selection`` – the selected parts' outline: ``view_3d.object_selected``; the active part (``object_active``) is
  worked out lighter by rule; ``outline_width`` 1 … 5 px (Blender's own range).
* The grid / floor colour follows the 3D view background by rule (no colour of its own).

Every value below is **Fresing's own choice** made for this study – none is copied from a program's theme file or
picture (none could be read from a vendor page from this machine: ``others.md``). Names are neutral (study rule).

    python3 tasks/0562/cad_modes.py           # every draft with its check
"""
from __future__ import annotations

import colorsys
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
_spec = importlib.util.spec_from_file_location("colours", os.path.join(ROOT, "fresing_render", "core", "colours.py"))
C = importlib.util.module_from_spec(_spec)
sys.modules["colours"] = C
_spec.loader.exec_module(C)
_spec = importlib.util.spec_from_file_location("modes_proto", os.path.join(ROOT, "tasks", "0549", "modes_proto.py"))
P = importlib.util.module_from_spec(_spec)
sys.modules["modes_proto"] = P
_spec.loader.exec_module(P)

GRADIENTS = ("SINGLE_COLOR", "LINEAR", "RADIAL")
FRESING_LIGHT = {"text": "#000000", "panels": "#C4C4C4"}     # 0549 pick 3


class Draft:
    """One built-in mode draft: ``base`` Dark / Light, ``colours`` = 0549's keys, + the additions."""

    def __init__(self, key, name, base, colours, *, gradient="SINGLE_COLOR", view3d_top=None, selection=None,
                 outline=1, grid=True, words=""):
        self.key, self.name, self.base, self.words = key, name, base, words
        self.colours = dict(colours)
        self.gradient, self.view3d_top, self.selection, self.outline, self.grid = (
            gradient, view3d_top, selection, outline, grid)

    def to_dict(self) -> dict:
        """What a ``.frmode`` / the mode table would hold (0549's ``Mode.to_dict`` + the additions)."""
        d = {"format": 2, "kind": "fresing-mode", "name": self.name, "level": "builtin", "base": self.base,
             "changed": dict(self.colours)}
        if self.gradient != "SINGLE_COLOR":
            d["changed"]["view3d_top"] = self.view3d_top
            d["gradient"] = self.gradient
        if self.selection:
            d["changed"]["selection"] = self.selection
        if self.outline != 1:
            d["outline"] = self.outline
        return d


DRAFTS = (
    Draft("cool_light", "Cool light", "Light",
          {**FRESING_LIGHT, "panels": "#CDD3DA", "view3d": "#F4F6F9"},
          gradient="LINEAR", view3d_top="#B7C4D3", selection="#1F5FD1", outline=2,
          words="Light panels with a cool tint; the 3D view a blue-grey gradient, darker at the top, almost white at "
                "the bottom; selected parts outlined in blue."),
    Draft("soft_light", "Soft light", "Light",
          {**FRESING_LIGHT, "view3d": "#D3D6DA"},
          gradient="LINEAR", view3d_top="#FBFBFC", selection="#1F5FD1", outline=2,
          words="Fresing Light's panels; the 3D view a neutral light-grey gradient, white at the top, grey at the "
                "bottom; selected parts outlined in blue."),
    Draft("cool_dark", "Cool dark", "Dark",
          {"view3d": "#1E2329"},
          gradient="LINEAR", view3d_top="#4A5563", selection="#6FA8FF", outline=2,
          words="Dark's panels; the 3D view a dark blue-grey gradient, lighter at the top; selected parts outlined in "
                "a light blue."),
)
REFERENCE = (   # today's modes, for comparison in the checks
    Draft("dark", "Dark (today)", "Dark", {}),
    Draft("fresing_light", "Fresing Light (0549)", "Light", dict(FRESING_LIGHT)),
)


def lighter(c, t=0.35) -> str:
    return C.mix(c, "#FFFFFF", t)


def grid_of(top, bottom) -> str:
    """The grid follows the background: a step darker than the middle on a light ground, lighter on a dark one."""
    mid = C.mix(top, bottom, 0.5)
    return C.mix(mid, "#000000", 0.28) if C.luminance(mid) > 0.18 else C.mix(mid, "#FFFFFF", 0.22)


def theme_of(d: Draft, bases: dict) -> dict:
    """{field path: "#RRGGBB"} (+ the background type under "view_3d.space.gradients.background_type")."""
    th = P.theme_of(P.Mode(d.name, "builtin", d.base, d.colours), bases)
    bottom = d.colours.get("view3d", th["view_3d.space.gradients.gradient"])
    top = d.view3d_top or bottom
    th["view_3d.space.gradients.gradient"] = bottom
    th["view_3d.space.gradients.high_gradient"] = top
    th["view_3d.space.gradients.background_type"] = d.gradient
    if d.view3d_top or "view3d" in d.colours:
        g = grid_of(top, bottom)
        th["view_3d.grid"] = th["view_3d.grid_major"] = g
        dark3d = C.luminance(C.mix(top, bottom, 0.5)) < 0.18
        th["view_3d.space.text"] = "#E6E6E6" if dark3d else "#000000"
    if d.selection:
        th["view_3d.object_selected"] = d.selection
        # the active part: lighter on a dark 3D view (as Blender's own orange), darker on a light one – a lighter
        # blue on a near-white ground hardly showed (first picture of "Cool light", 7 Dec)
        light3d = C.luminance(C.mix(top, bottom, 0.5)) >= 0.18
        th["view_3d.object_active"] = C.mix(d.selection, "#000000", 0.3) if light3d else lighter(d.selection)
    th["view_3d.outline_width"] = d.outline
    return th


# meaning colours drawn in the 3D view (core/colours.MEANING without the selection orange the mode may replace)
MEANING_3D = {k: v for k, v in C.MEANING.items() if k != "Blender's selection orange"}


def check(th: dict, app="#479B29") -> list:
    """[(words, value, need, ok)]: 0549's text lines, then the 3D lines this study adds."""
    out = [(w, r, n, ok) for w, r, n, ok in P.check({**th, "view_3d.space.gradients.gradient":
                                                     th["view_3d.space.gradients.gradient"]})]
    ends = {"top": th["view_3d.space.gradients.high_gradient"], "bottom": th["view_3d.space.gradients.gradient"]}
    for e, g in ends.items():
        r = C.contrast(th["view_3d.space.text"], g)
        out.append((f"Text in the 3D view ({e})", round(r, 1), 3.0, r >= 3.0))
    sel = th["view_3d.object_selected"]
    for e, g in ends.items():
        r = C.contrast(sel, g)
        out.append((f"Selection outline on the 3D view ({e})", round(r, 1), 3.0, r >= 3.0))
    for e, g in ends.items():
        r = C.contrast(th["view_3d.object_active"], g)
        out.append((f"Active part's outline on the 3D view ({e})", round(r, 1), 3.0, r >= 3.0))
    for name, m in MEANING_3D.items():
        de = C.delta_e(sel, m)
        out.append((f"Selection apart from the {name} (ΔE)", round(de), C.MEANING_DE, de >= C.MEANING_DE))
    de = C.delta_e(sel, app)
    out.append(("Selection apart from the app colour (ΔE)", round(de), C.MEANING_DE, de >= C.MEANING_DE))
    for kind in ("deuteranopia", "protanopia"):
        de = min(C.delta_e(C.cvd(sel, kind), C.cvd(C.MEANING[n], kind)) for n in ("clash red", "warning amber"))
        out.append((f"Selection apart from clash red / amber ({kind})", round(de), C.CVD_DE, de >= C.CVD_DE))
    out.append(("Selection colour off the panel markers", 0, 0, C.is_safe(sel)))
    for e, g in ends.items():
        r = C.contrast(th["view_3d.grid"], g)
        out.append((f"Grid visible but quiet ({e})", round(r, 2), 1.3, 1.3 <= r <= 4.5))
    # meaning colours on the ground: they have dark outlines / halos (0549) – a number, not a red line
    return out


def meaning_on_ground(th: dict) -> dict:
    ends = (th["view_3d.space.gradients.high_gradient"], th["view_3d.space.gradients.gradient"])
    return {n: round(min(C.contrast(m, g) for g in ends), 1) for n, m in MEANING_3D.items()}


def bases() -> dict:
    return P.bases_from_probe(os.path.join(ROOT, "tasks", "0549", "theme_values.json"))


def main():
    b = bases()
    out = {}
    for d in REFERENCE + DRAFTS:
        th = theme_of(d, b)
        lines = check(th)
        bad = [x for x in lines if not x[3]]
        print(f"\n{d.name} [{d.base}, {d.gradient}]: {len(bad)} red line(s)")
        for w, v, n, ok in lines:
            print(f"  {'ok ' if ok else 'RED'} {w}: {v} (need {n})")
        print("  meaning colours on the 3D ground (lowest of the two ends):", json.dumps(meaning_on_ground(th)))
        out[d.key] = dict(name=d.name, mode=d.to_dict(), red=len(bad), lines=lines, meaning=meaning_on_ground(th),
                          fields={k: th[k] for k in ("view_3d.space.gradients.background_type",
                                                     "view_3d.space.gradients.high_gradient",
                                                     "view_3d.space.gradients.gradient", "view_3d.grid",
                                                     "view_3d.object_selected", "view_3d.object_active",
                                                     "view_3d.space.text", "regions.sidebars.back",
                                                     "user_interface.panel_text", "user_interface.wcol_regular.inner",
                                                     "user_interface.wcol_regular.text")})
    with open(os.path.join(HERE, "cad_modes_result.json"), "w") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
