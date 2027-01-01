"""The Sea's rows in 5 Scene & Render > Background & surroundings (task 0402): Ocean type, then 9 Simple controls
(task 0554: Hs and Tp first, typed up front), a fold More with the other 16, Sea presets and one line of warnings at
the bottom (never a refusal)."""

from __future__ import annotations

import bpy

from . import units_fields as UF
from ..core import offshore_units as U
from ..core import sea_types as T
from ..core import underwater as under
from ..core import weather as weather_core
from . import sea_settings, shore_maps


def draw(layout, col, context, s, bg: str) -> None:
    """``col``: the split column of Background & surroundings (labels left); ``layout``: the panel (for the fold)."""
    from .ops_scene import draw_start_scene
    from .ui import fold, hint, wrap
    sea = s.sea
    custom = sea.type == T.CUSTOM
    col.prop(sea, "type", text="Ocean type")
    row = col.row(align=True)                      # always there: the panel stays still
    changed = not custom and bool(T.changed_keys(sea_settings.values(context.scene), sea.type))
    row.label(text=sea_settings.title(context.scene) if not custom else "The sea of older projects",
              icon="MOD_OCEAN")
    sub = row.row(align=True)
    sub.enabled = changed
    sub.operator("fresing.sea_reset", text="", icon="LOOP_BACK")
    if custom:
        col.prop(s, "sea_state", text="Sea")       # a drop-down: "From the wind" was cut off as a button
        _state_line(col, context)
        draw_start_scene(col, context, ["sea_state", "water_level", "sea"])   # Build puts the start scene's sea back (0160)
    else:
        UF.prop(col, sea, "hs", text="Height Hs")          # task 0554 (0550 row 11): what an offshore engineer types
        col.prop(sea, "tp", text="Period Tp (s)")
        col.prop(sea, "beaufort", text="How rough (Bft)")
        col.prop(sea, "state_code", text="Sea state")
        _state_line(col, context)
        UF.prop(col, sea, "from_deg", text="Waves from")
        UF.prop(col, sea, "swell_hs", text="Swell")
        col.prop(sea, "swell_from", text="Swell from (°)")
        draw_start_scene(col, context, ["water_level", "sea"])
    if bg == "SEA":
        UF.prop(col, s, "water_level", text="Water level")
        _suggestion(col, context, s)
        UF.prop(col, s, "sea_depth", text="Water depth")
        _cable_depths(col, context)
        col.prop(s, "sea_floor", text="Detailed ocean floor")
        if s.sea_floor:
            col.prop(s, "sea_floor_kind", text="Ocean floor")
            col.prop(s, "sea_floor_much", text="How much lies on it", slider=True)
            col.prop(s, "sea_floor_shuffle", text="Shuffle")
            col.prop(s, "sea_floor_left", text="Things people left behind")
    UF.prop(col, s, "sea_clarity", text="Water clarity")
    col.prop(s, "sea_under_look", text="Look under water")
    r = col.row()                                  # task 0841: always there
    r.active = False
    r.label(text=clarity_words(s))
    if bg == "SEA":
        col.prop(s, "sea_cutaway", text="Cut-away behind the stern")
        from .ui import _shows
        if s.sea_cutaway and _shows(context, "scene.sea_ground"):
            col.prop(s, "sea_cut_ground", text="Show the ground in the cut-away")
        if s.sea_cutaway:
            _cut_camera(col, context, s)
    r = col.row(heading="Waves")
    r.prop(s, "sea_foam", text="Foam")
    r.prop(s, "sea_moving", text="Moving")
    r = col.row()                                  # task 0864a: a Simple sea has no waves to get wet by
    r.enabled = s.env_detail == "DETAILED"
    r.prop(s, "water_edge", text="Wet edges and foam")
    _draw_under(layout, context, s)
    if custom:
        return
    hint(layout, context, shore_maps.words(context.scene) or T.words(sea_settings.values(context.scene)))     # wraps: never cut off
    _draw_more(layout, context, s)
    lines = T.warnings(sea_settings.values(context.scene))
    if lines:
        wrap(layout, context, lines[0], icon="ERROR")
    else:
        hint(layout, context, "Every number is one a real sea can have.")


def _draw_under(layout, context, s) -> None:
    """Task 0841: the sliders of the look under water; a look puts them where it wants them."""
    from . import underwater as BU
    from .ops_scene import draw_start_scene
    from .ui import fold, split_props
    changed = under.changed(s.sea_under_look, BU.values(s))
    body = fold(layout, "fr_sea_under", "Adjust the look under water", "OPTIONS", state="changed" if changed else "")
    if body:
        col = split_props(body)
        for k in under.SLIDERS:
            col.prop(s, k.prop, text=k.name, slider=True)
        r = body.row()
        r.enabled = changed
        r.operator("fresing.under_look_reset", icon="LOOP_BACK")
    draw_start_scene(layout, context, ["sea_under_look", *(k.prop for k in under.SLIDERS)])


def clarity_words(s) -> str:
    """Task 0841: how far one sees a hull through this water – the clarity is where a thing has faded away."""
    from . import underwater as BU
    return f"A hull shows up to {U.show('depth', under.seen_to(BU.clarity(s)))} away"


def cable_depth_words(scene) -> str:
    """Task 0554 (0550: the sea 35 m, the cable's Into the sea 15 m): which water depth each cable into the sea lies at
    – "Cable 'Export': from the sea" / "Cable 'Export': its own 15 m". '' without one."""
    from ..core import words as W
    from . import paths_sea
    own = [it for it in paths_sea.sea_cables(scene) if float(it.sea_depth) > 0.0]
    if not paths_sea.sea_cables(scene):
        return ""
    if not own:
        n = len(paths_sea.sea_cables(scene))
        return f"{W.plural(n, 'cable')} into the sea: on this seabed"
    first = own[0]
    more = f" (+{len(own) - 1})" if len(own) > 1 else ""
    return f"Cable '{first.name}' lies at its own {U.show('depth', float(first.sea_depth))}{more}"


def _suggestion(col, context, s) -> None:
    """Task 0851c: what the app put in Water level for a hull. A project's state: it stays when another level is typed
    (the panel stays still)."""
    import textwrap

    from . import draught
    from .ui import _chars_per_line
    text = draught.words(s)
    if not text:
        return
    lines = textwrap.wrap(text, _chars_per_line(context, 22))
    for k in range(max(2, len(lines))):
        r = col.row()
        r.active = False
        r.scale_y = 0.8
        r.label(text=lines[k] if k < len(lines) else "")


def _cable_depths(col, context) -> None:
    """One greyed line under the water depth while a cable goes into the sea (a cable is a project's state: the row
    does not come and go while you type)."""
    text = cable_depth_words(context.scene)
    if text:
        r = col.row()
        r.active = False
        r.label(text=text, icon="MOD_OCEAN")


def _cut_camera(col, context, s) -> None:
    """Task 0532d: "Keep the touch-down in view" and "Fit to the camera" while a cable goes into the sea, and ONE line
    under them that is always there (the panel stays still): grey, or red when the camera is too low."""
    import textwrap

    from . import sea_cut
    from .ui import _chars_per_line, wrap
    if sea_cut.box_cable(context.scene) is None:
        return
    row = col.row(align=True)
    row.prop(s, "sea_cut_camera", text="Keep the touch-down in view")
    row.operator("fresing.sea_cut_fit", text="", icon="CAMERA_DATA")
    text, bad = sea_cut.status(context.scene)
    width = _chars_per_line(context, 22)
    n = max(len(textwrap.wrap(t, width)) for t in sea_cut.TEXTS)     # as many lines as the longest state needs
    lines = (textwrap.wrap(text, width) + [""] * n)[:n]
    box = col.column(align=True)
    box.active = bad                                                  # grey unless the camera is too low
    for i, line in enumerate(lines):                                  # (each fits: one row each)
        wrap(box, context, line, icon=("ERROR" if bad else "CAMERA_DATA") if i == 0 else "BLANK1", alert=bad)


def _state_line(col, context) -> None:
    """One greyed line under the sea state: its name with Hs and period (task 0531)."""
    r = col.row()
    r.active = False
    r.label(text=sea_settings.state_line(context.scene))


def _draw_more(layout, context, s) -> None:
    from .ui import fold, hint, split_props
    sea = s.sea
    body = fold(layout, "fr_sea_more", "More: waves, swell, current, foam", "PREFERENCES",
                state=f"{len(T.MORE)} settings")
    if not body:
        return
    t = T.TYPES.get(sea.type)
    if t is not None:
        names = [weather_core.PRESETS[w][0] for w in t.weather if w in weather_core.PRESETS]
        hint(body, context, f"{t.title}: {t.what}. Goes with the weather {' or '.join(names)}.")
    col = split_props(body)
    vals = sea_settings.values(context.scene)
    r = col.row()
    r.active = False
    r.label(text=T.wavelength_words(vals))
    col.prop(sea, "fetch", text="Fetch (km)")
    col.prop(sea, "gamma", text="Wave groups")
    col.prop(sea, "spread", text="Crest length")
    col.prop(sea, "seed", text="Another sea")
    _later(col, sea, "bigger_wave", "Big wave")
    col.separator()
    col.prop(sea, "swell_tp", text="Swell period (s)")
    UF.prop(col, sea, "swell2_hs", text="2nd swell")
    col.prop(sea, "swell2_from", text="2nd swell from (°)")
    col.prop(sea, "swell2_tp", text="2nd swell period")
    col.prop(sea, "swell_spread", text="Swell crests")
    col.separator()
    col.prop(sea, "chop", text="Sharp crests")
    col.prop(sea, "current", text="Current")
    col.prop(sea, "current_from", text="Current from (°)")
    UF.prop(col, s, "sea_depth", text="Water depth")
    col.separator()
    col.prop(sea, "ripples", text="Ripples")
    col.prop(sea, "foam_amount", text="Foam amount")
    col.prop(sea, "foam_fade", text="Foam fade (s)")
    col.prop(sea, "height_scale", text="Height x")
    col.prop(sea, "quality", text="Quality")
    _draw_fine(body, context)
    pr = body.column(align=True)
    pr.menu("FRESING_MT_sea_presets", text="Use a sea preset", icon="PRESET")
    pr.operator("fresing.sea_preset_save", text="Save as my preset…", icon="FILE_TICK")


def _draw_fine(layout, context) -> None:
    """Task 0404: the fine sea of this shot – its state on a row that is always there, and its buttons."""
    from . import sea_detail
    state, words = sea_detail.status(context.scene)
    if state in ("none", "low"):
        r = layout.row()
        r.active = False
        r.label(text=words or "The sea looks the same at every quality", icon="INFO")
        return
    box = layout.column(align=True)
    r = box.row()
    r.active = state != "missing"
    r.label(text=words, icon={"made": "CHECKMARK", "running": "TIME"}.get(state, "INFO"))
    row = box.row(align=True)
    if state == "running":
        row.operator("fresing.sea_fine_cancel", text="Cancel", icon="CANCEL")
    elif state == "missing":
        row.operator("fresing.sea_fine_make", text="Make the fine sea", icon="MOD_OCEAN")
        row.operator("fresing.sea_fine_delete", text="", icon="TRASH")
    else:
        row.operator("fresing.sea_fine_delete", text="Delete the fine sea", icon="TRASH")


def _later(col, sea, key: str, label: str) -> None:
    """A control of a later task: drawn greyed, its tooltip says when it comes."""
    r = col.row()
    r.enabled = False
    r.prop(sea, key, text=f"{label} (later)")


class FRESING_MT_sea_presets(bpy.types.Menu):
    """The Sea presets of your Locations (Mine, Department, Company)"""
    bl_label = "Sea presets"
    bl_idname = "FRESING_MT_sea_presets"

    def draw(self, context):
        layout = self.layout
        found = sea_settings.presets()
        if not found:
            layout.label(text="No sea presets yet: save one with 'Save as my preset…'", icon="INFO")
            return
        for _key, name, path, loc in found:
            op = layout.operator("fresing.sea_preset_load", text=f"{name}  ·  {loc.badge}")
            op.path = path


CLASSES = (FRESING_MT_sea_presets,)
