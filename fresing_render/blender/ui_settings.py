"""The Fresing Settings window's panel (task 0271): a row of tabs along the top, one page of settings under it.

The window itself is ops_settings.py (made like an output window of Make: ``ops_setup.open_window`` with the screen
mark ``fr_settings``); ``FRESING_PT_settings_window`` draws in the window's **toolbar region** – the region of 0260's
left panel –, made as wide as the window, with the side panel, header, overlays and Blender's tool buttons off there
(the owner's check of 21 Nov: no tabs, no 3D view, no headers – a side panel always draws a tab strip, even for one
panel).

**The pages** are ``TABS`` in order: (key, title, icon, draw function). The properties stay where they always were
(``prefs.FRESING_AP_prefs``, the usage file's switches on the window manager): only their drawing moved here. A later
task adds its page by putting one entry into ``TABS`` at its place – ``LATER`` names the pages planned (task 0272:
Locations, Exports; task 0273: Materials), so a test can say where they go.
"""

from __future__ import annotations

import bpy

from . import ui
from .ops_setup import SETTINGS_MARK

LATER = ()                 # (0273 put Materials after Locations + Exports)


def _prefs():
    from . import prefs
    return prefs.get()


def _no_prefs(layout) -> None:
    layout.label(text="Fresing Render's settings are not there (is the extension switched on?)", icon="ERROR")


def draw_general(layout, context) -> None:
    from . import prefs
    p = _prefs()
    if p is None:
        return _no_prefs(layout)
    prefs.draw_general(layout, p)
    layout.separator()
    draw_text_size(layout, context)                 # task 0557: the text size, also for a user who skipped the set-up
    layout.separator()
    draw_view(layout, context, p)                   # task 0525: zoom where the mouse points, turn about the pointer
    layout.separator()
    draw_import(layout, context, p)                 # task 0342: ask for import settings, the saved ones
    layout.separator()
    from . import gpu_choice
    gpu_choice.draw_settings(layout)                # task 0296: which GPU draws, which renders
    layout.separator()
    from . import render_pace
    render_pace.draw_settings(layout, context)      # task 0567: load, max °C, quiet hours, when the queue is done
    layout.separator()
    draw_own_gear(layout, context, p)               # task 0606: Make lifting gear's first button


def draw_own_gear(layout, context, p) -> None:
    """Task 0606: Settings > General > Own lifting gear – which Keep button of Make lifting gear is first and blue."""
    col = layout.column()
    col.label(text="Own lifting gear", icon="OUTLINER_OB_ARMATURE")
    col.row().prop(p, "own_gear_keep", expand=True)


def draw_text_size(layout, context) -> None:
    """Task 0557: Settings > General > Text size – the set-up's three buttons, kept over a restart."""
    from . import view_start
    col = layout.column()
    col.label(text="Text size", icon="FONT_DATA")
    view_start.draw_choice(col, context, later=False)


def draw_view(layout, context, p) -> None:
    """Task 0525: Settings > General > View – the two switches of moving the 3D view (0519's zoom, 0564's turn)."""
    from . import ui
    col = layout.column()
    col.label(text="View", icon="VIEW3D")
    try:
        col.prop(context.preferences.inputs, "use_zoom_to_mouse", text="Zoom where the mouse points")
    except AttributeError:
        pass
    col.prop(p, "view_pointer")
    ui.hint(col, context, "Home and a double-click with the middle mouse button always show the whole model")


def draw_import(layout, context, p) -> None:
    """Task 0342: "Ask for import settings at each import" and, when they are saved, what they are."""
    col = layout.column()
    col.label(text="Import", icon="IMPORT")
    col.prop(p, "import_ask")
    from . import import_settings
    line = import_settings.saved_line()
    if line:
        ui.hint(col, context, line)
        col.operator("fresing.import_saved_clear", icon="X")
    elif not p.import_ask:
        ui.hint(col, context, "Nothing saved yet: files come in with the default settings")


def draw_locations(layout, context) -> None:
    from . import ui_locations
    ui_locations.draw_locations(layout, context)


def draw_exports(layout, context) -> None:
    from . import ui_locations
    ui_locations.draw_exports(layout, context)


def draw_materials(layout, context) -> None:
    """Task 0273: where own materials are kept, what the Materials folders hold, the ones that cannot be used."""
    from . import locations
    from . import material_picker as MP
    layout.operator("fresing.materials", text="Open the Assets window", icon="MATERIAL")
    layout.separator()
    path = locations.save_folder(MP.KIND, make=False)
    ui.wrap(layout, context, ("Save as my material… saves into: " + path) if path
            else locations.no_folder_text(MP.KIND), icon="FILE_FOLDER" if path else "ERROR")
    own = MP.own_entries()
    counts: dict = {}
    for e in own:
        counts[e.badge] = counts.get(e.badge, 0) + 1
    for badge, n in sorted(counts.items()):
        layout.label(text=f"{badge}: {ui.plural(n, 'material')}", icon="FILE_FOLDER")
    if not own:
        ui.hint(layout, context, "No materials of your own yet. A material is a folder with material.json and a "
                                 "picture: copy one into a Materials folder to share it")
    broken = [e for e in own if not e.ok]
    for e in broken[:8]:
        ui.wrap(layout, context, f"{e.name}: {'; '.join(e.problems)}", icon="ERROR")
    layout.separator()
    ui.hint(layout, context, "More Materials folders (your company's, your department's): the Locations tab")
    layout.operator("fresing.mat_refresh", text="Look in the folders again", icon="FILE_REFRESH")


def draw_assets(layout, context) -> None:
    """Task 0357: the Fresing assets pack – found or not, its facts, Check the pack, the switch for new projects."""
    from . import ui_assets
    ui_assets.draw_assets(layout, context)


def draw_units(layout, context) -> None:
    """Task 0536b: Settings > Units (``ui_units.draw_page``)."""
    from . import ui_units
    ui_units.draw_page(layout, context)


def draw_side_panel(layout, context) -> None:
    from . import ops_usage, prefs
    p = _prefs()
    if p is None:
        return _no_prefs(layout)
    layout.label(text="Sections", icon="MENU_PANEL")
    prefs.draw_side_panel(layout, p)
    col = layout.column()                            # task 0481a: the side panel's look
    col.prop(p, "side_one_open")
    col.prop(p, "side_lines")
    layout.separator()
    ops_usage.draw_panel_switches(layout, context)


def draw_lessons(layout, context) -> None:
    from . import prefs
    p = _prefs()
    if p is None:
        return _no_prefs(layout)
    prefs.draw_lessons(layout, p)


def draw_backups(layout, context) -> None:
    from . import prefs
    p = _prefs()
    if p is None:
        return _no_prefs(layout)
    prefs.draw_backups(layout, p)


def draw_updates(layout, context) -> None:
    from . import prefs
    p = _prefs()
    if p is None:
        return _no_prefs(layout)
    prefs.draw_updates(layout, p)
    from . import assets_install
    assets_install.draw(layout, context)            # task 0358: a newer Fresing assets pack, Download


def draw_usage(layout, context) -> None:
    from . import ops_usage
    ops_usage.draw_window(layout, context)


def draw_keys(layout, context) -> None:
    """Task 0295: every key of the app, Fresing's own changeable, the key sheet."""
    from . import keys
    keys.draw(layout, context)


def draw_about(layout, context) -> None:
    from . import about
    about.draw_about(layout, width=chars(context))


# ---------------------------------------------------------------------------
# Look (task 0477a: Colours; task 0549b: the look + the app colour and the highlight colour)
# ---------------------------------------------------------------------------

_SWATCH: dict = {"pcoll": None, "ids": {}}
MEANING_LINE = ("Clash red, warnings, the picking magenta and the joint's yellow arrow keep their colours: they mean "
                "something.")


def swatch(hex_: str) -> int:
    """A small square icon of one colour (``bpy.utils.previews``), made once per colour; 0 where there is none."""
    if bpy.app.background:
        return 0
    from ..core import colours as C
    key = C.hexc(hex_)
    got = _SWATCH["ids"].get(key)
    if got:
        return got
    try:
        import bpy.utils.previews as previews
        if _SWATCH["pcoll"] is None:
            _SWATCH["pcoll"] = previews.new()
        r, g, b = C.floats(key)
        n = 16
        prev = _SWATCH["pcoll"].new(key)
        prev.icon_size = (n, n)
        edge = (0.08, 0.08, 0.08, 1.0)
        px = []
        for y in range(n):
            for x in range(n):
                px += edge if x in (0, n - 1) or y in (0, n - 1) else (r, g, b, 1.0)
        prev.icon_pixels_float = px
        _SWATCH["ids"][key] = prev.icon_id
        return prev.icon_id
    except Exception:  # noqa: BLE001 - a button without its swatch
        return 0


def free_swatches() -> None:
    if _SWATCH["pcoll"] is not None:
        import bpy.utils.previews as previews
        try:
            previews.remove(_SWATCH["pcoll"])
        except Exception:  # noqa: BLE001
            pass
    _SWATCH.update(pcoll=None, ids={})


def _presets(layout, which: str, now_hex: str, active: bool = True) -> None:
    from ..core import colours as C
    flow = layout.grid_flow(row_major=True, columns=4, even_columns=True, align=True)
    for key, title, h, _tip in C.PRESETS:
        sid = swatch(h)
        on = active and C.same(now_hex, h)
        kw = {"icon_value": sid} if sid else {"icon": "COLOR"}
        op = flow.operator("fresing.colour_preset", text=title, depress=on, **kw)
        op.which, op.key = which, key


def _lines(layout, context, hex_: str) -> None:
    from ..core import colours as C
    from ..core import modes as M
    from . import ui_colours
    for w in C.warnings(hex_):
        ui.wrap(layout, context, w, icon="ERROR", alert=True)
    for n in M.notes(hex_, ui_colours.ground()):            # task 0549b: true on the look in use
        ui.hint(layout, context, n)


ARROW_SETTINGS = ("joint_arrow_slide", "joint_arrow_rotate", "joint_arrow_edge", "joint_arrow_behind",
                  "joint_arrow_label", "joint_arrow_size")


def draw_joint_arrows(layout, context, p) -> None:
    """Task 0502 (owner's picks 4 Dec 2026): how a clicked joint's arrow is drawn in the view – six settings, kept per
    user like the colours."""
    col = layout.column()
    col.label(text="Joint arrows", icon="EMPTY_SINGLE_ARROW")
    ui.hint(col, context, "The arrow of a joint you click in 4 Motion > Joints. It stays yellow: yellow means \"this "
                          "moves\"")
    sp = ui.split_props(col)
    for name in ARROW_SETTINGS:
        sp.prop(p, name)


def draw_part_show(layout, context, p) -> None:
    """Task 0476a (owner's picks 4 Dec 2026): how a click on a list row shows its parts in the view – one drop-down per
    kind of list, the owner's standards, Reset to standard; kept per user like the colours."""
    from ..core import part_show as P
    from . import part_show
    col = layout.column()
    col.label(text="Show a row's parts", icon="RESTRICT_SELECT_OFF")
    ui.hint(col, context, "A click on a row of a list (a paint group, a joint, a cable …) shows its parts in the view "
                          "in the highlight colour – a picture, never a selection. Esc or a click in the view ends it")
    sp = ui.split_props(col)
    for k in P.KINDS:
        sp.prop(p, P.setting(k.key))
    ui.hint(col, context, "Rest faded looks like a lesson pointing at a part. Very big rows are drawn simpler: tint + "
                          "boxes, then boxes")
    row = col.row()
    row.enabled = not part_show.is_standard(p)
    row.operator("fresing.settings_part_show_reset", text="Reset to standard", icon="LOOP_BACK")


def draw_blender_switch(layout, context) -> None:
    """Task 0647 (owner 11 Dec 2026): the Fresing Render | Blender switch at the top bar's right end, off by default.
    The value is the user's own file (``blender_switch``), never a preference."""
    from . import blender_switch
    col = layout.column()
    col.label(text="Top bar", icon="TOPBAR")
    col.prop(context.window_manager, blender_switch.SETTING)
    ui.hint(col, context, "For users who know Blender. Fresing > Show all of Blender always works")


def draw_colours(layout, context) -> None:
    """Task 0477a (owner's picks 4 Dec 2026): the app colour – four presets + an own colour, the shades in use – the
    highlight colour (the app colour, or one of its own), Back to Fresing Green / the company's colour."""
    from ..core import colours as C
    from . import app_colour
    p = _prefs()
    if p is None:
        return _no_prefs(layout)
    a = app_colour.app(p)
    from . import modes, ui_colours
    s = ui_colours.palette().app                               # task 0549b: the shades on the look in use
    col = layout.column()
    col.label(text="Look", icon="SHADING_SOLID")               # task 0549b: Dark · Fresing Light · Follow Windows
    modes.draw_row(col, context)
    ui.hint(col, context, "Kept for you, never in a project. The plain Blender of this install keeps the look you "
                          "had last when it starts next")
    ui.gap(layout, line=True)

    col = layout.column()
    col.label(text="App colour", icon="COLOR")
    ui.hint(col, context, "Menus, the main button of each section, ticked boxes, the picked list row, the section tabs "
                          "and Make's icons")
    _presets(col, "app", a)
    row = col.row(align=True)
    row.label(text="Own colour")
    row.prop(p, "app_colour", text="")
    line = col.row(align=True)
    line.active = False
    line.label(text=f"In use: {C.title_of(a)}")
    line.label(text=f"buttons {s.fill}", icon_value=swatch(s.fill) or 0)
    line.label(text=f"lines {s.line}", icon_value=swatch(s.line) or 0)
    _lines(col, context, a)
    ui.gap(layout, line=True)

    col = layout.column()
    col.label(text="Highlight colour", icon="LIGHT")
    ui.hint(col, context, "A joint's parts in the view and the lesson highlight")
    col.prop(p, "highlight_same")
    if not p.highlight_same:
        h = app_colour.highlight_hex(p)
        _presets(col, "highlight", h)
        row = col.row(align=True)
        row.label(text="Own colour")
        row.prop(p, "lesson_colour", text="")
        line = col.row()
        line.active = False
        line.label(text=f"In use: {C.title_of(h)}", icon_value=swatch(h) or 0)
        _lines(col, context, h)
    ui.gap(layout, line=True)

    draw_joint_arrows(layout, context, p)
    ui.gap(layout, line=True)

    draw_part_show(layout, context, p)                         # task 0476a
    ui.gap(layout, line=True)

    draw_blender_switch(layout, context)                       # task 0647
    ui.gap(layout, line=True)

    col = layout.column()
    row = col.row()
    row.enabled = not app_colour.is_back(p)
    row.operator("fresing.colours_back", text=app_colour.back_title(), icon="LOOP_BACK")
    ui.hint(col, context, MEANING_LINE)
    ui.hint(col, context, "Your colours are kept for you, never in a project: renders, videos and the web 3D page "
                          "use the brand kit's colours")


TABS = (
    ("general", "General", "PREFERENCES", draw_general),
    ("locations", "Locations", "FILE_FOLDER", draw_locations),       # task 0272
    ("exports", "Exports", "EXPORT", draw_exports),                  # task 0272
    ("materials", "Materials", "MATERIAL", draw_materials),          # task 0273
    ("assets", "Assets", "ASSET_MANAGER", draw_assets),              # task 0357
    ("panel", "Side panel", "MENU_PANEL", draw_side_panel),
    ("colours", "Look", "COLOR", draw_colours),          # task 0477a; 0549b: titled "Look", the key stays "colours"
    ("units", "Units", "DRIVER_DISTANCE", draw_units),                  # task 0536b
    ("keys", "Keys", "KEYINGSET", draw_keys),                         # task 0295
    ("lessons", "Lessons", "LIGHT", draw_lessons),
    ("backups", "Backups", "FILE_BACKUP", draw_backups),
    ("updates", "Updates", "FILE_REFRESH", draw_updates),
    ("usage", "My usage", "TIME", draw_usage),
    ("about", "About", "INFO", draw_about),
)
KEYS = tuple(t[0] for t in TABS)
DEFAULT = "general"


def tab(key: str):
    """The entry of a tab (key, title, icon, draw), or None."""
    return next((t for t in TABS if t[0] == key), None)


def current() -> str:
    """The tab the window shows: the last one picked (kept in the preferences), else General."""
    p = _prefs()
    key = getattr(p, "settings_tab", "") if p is not None else ""
    return key if key in KEYS else DEFAULT


def chars(context) -> int:
    """About how many characters fit on a line of the window's panel."""
    region = getattr(context, "region", None)
    scale = context.preferences.system.ui_scale or 1.0
    return max(30, int((getattr(region, "width", 300) or 300) / scale / 6.5))


def per_row(width_px: float, scale: float) -> int:
    """How many tab buttons fit on one row of a panel ``width_px`` wide: all of them when the window is wide enough
    (about 86 px each at UI scale 1), else fewer – the tabs then wrap to a second row."""
    each = 86 * (scale or 1.0)
    return max(2, min(len(TABS), int(max(width_px - 20 * (scale or 1.0), 0) // each)))


def draw_tab_row(layout, context, key: str) -> None:
    region = getattr(context, "region", None)
    n = per_row(getattr(region, "width", 600) or 600, context.preferences.system.ui_scale or 1.0)
    col = layout.column(align=True)
    for i, (k, title, icon, _draw) in enumerate(TABS):
        if i % n == 0:
            row = col.row(align=True)
            row.scale_y = 1.2
        row.operator("fresing.settings_tab", text=title, depress=(k == key)).tab = k
    if len(TABS) % n:
        for _ in range(n - len(TABS) % n):
            row.label(text="")


class _Any:
    """A layout stand-in that takes every call (no window in a check)."""

    def __getattr__(self, name):
        return lambda *a, **k: self

    def __setattr__(self, name, value):
        pass

    def __iter__(self):                    # ``header, body = layout.panel(...)`` (the folds of Locations)
        return iter((self, self))


def draw_all(context) -> list:
    """Draw every tab into a stand-in layout (the PC check, the tests); returns the keys of the tabs that drew."""
    out = []
    for key, _title, _icon, draw in TABS:
        try:
            draw(_Any(), context)
        except Exception as exc:  # noqa: BLE001 - the caller says which tab failed
            print(f"Fresing Render: the settings tab {key} does not draw:", exc)
            continue
        out.append(key)
    return out


REGION = "TOOLS"           # the page sits in the 3D view's toolbar region: Blender draws no tab strip there


class FRESING_PT_settings_window(bpy.types.Panel):
    """Fresing Settings: the tabs along the top, the open page under them (task 0271)."""
    bl_space_type = "VIEW_3D"
    bl_region_type = REGION
    bl_label = "Fresing Settings"
    bl_options = {"HIDE_HEADER"}

    @classmethod
    def poll(cls, context):
        win = getattr(context, "window", None)
        try:
            return bool(win is not None and win.screen.get(SETTINGS_MARK))
        except (AttributeError, ReferenceError):
            return False

    def draw(self, context):
        layout = self.layout
        row = layout.row(align=True)
        row.scale_y = 1.2
        row.label(text="Fresing Settings", icon="PREFERENCES")
        right = row.row(align=True)
        right.alignment = "RIGHT"
        right.operator("fresing.settings_close", text="", icon="X", emboss=False)
        key = current()
        draw_tab_row(layout, context, key)
        ui.gap(layout)
        tab(key)[3](layout.column(), context)


CLASSES = (FRESING_PT_settings_window,)
