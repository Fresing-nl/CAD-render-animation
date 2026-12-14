"""The Fresing Settings window's panel (task 0271): a row of tabs along the top, one page of settings under it.

The window itself is ops_settings.py (made like an output window of Make: ``ops_setup.open_window`` with the screen
mark ``fr_settings``); ``FRESING_PT_settings_window`` draws in the window's **toolbar region** – the region of 0260's
left panel –, made as wide as the window, with the side panel, header, overlays and Blender's tool buttons off there
(the owner's check of 21 Nov: no tabs, no 3D view, no headers – a side panel always draws a tab strip, even for one
panel).

**The pages** (prep 0585f) are ``Page``s and their bodies ``Section``s (``core/settings_pages.py``), found in every
module of ``blender/`` that has a line ``SETTINGS_PAGES =`` / ``SETTINGS_SECTIONS =`` – a feature adds its rows in its
own module, at a free ``order`` between its neighbours, and never edits this file. ``TABS`` / ``KEYS`` / ``tab()`` /
``draw_all`` give the same answers as before. The properties are ``prefs.FRESING_AP_prefs``'s; a feature may declare
its own in its module (``PREFS``, see prefs.py).
"""

from __future__ import annotations

import bpy

import importlib
import os
import re

from ..core import settings_pages as SP
from ..core.settings_pages import Page, Section
from . import ui
from .ops_setup import SETTINGS_MARK

LATER = ()                 # (0273 put Materials after Locations + Exports)


def _prefs():
    from . import prefs
    return prefs.get()


def _no_prefs(layout) -> None:
    layout.label(text="Fresing Render's settings are not there (is the extension switched on?)", icon="ERROR")


def _general(layout, context, p) -> None:
    from . import prefs
    prefs.draw_general(layout, p)


def _text_size(layout, context, p) -> None:
    draw_text_size(layout, context)                 # task 0557: the text size, also for a user who skipped the set-up


def _view(layout, context, p) -> None:
    draw_view(layout, context, p)                   # task 0525: zoom where the mouse points, turn about the pointer


def _gpu(layout, context, p) -> None:
    from . import gpu_choice
    gpu_choice.draw_settings(layout)                # task 0296: which GPU draws, which renders


def draw_general(layout, context) -> None:
    """The General page (kept as a name: the tour and tests call it)."""
    draw_page(layout, context, "general")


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


def _side_sections(layout, context, p) -> None:
    from . import prefs
    layout.label(text="Sections", icon="MENU_PANEL")
    prefs.draw_side_panel(layout, p)


def _side_look(layout, context, p) -> None:
    col = layout.column()                            # task 0481a: the side panel's look
    col.prop(p, "side_one_open")
    col.prop(p, "side_lines")


def _panel_switches(layout, context, p) -> None:
    from . import ops_usage
    ops_usage.draw_panel_switches(layout, context)


def _lessons(layout, context, p) -> None:
    from . import prefs
    prefs.draw_lessons(layout, p)


def _backups(layout, context, p) -> None:
    from . import prefs
    prefs.draw_backups(layout, p)


def _updates(layout, context, p) -> None:
    from . import prefs
    prefs.draw_updates(layout, p)


def _assets_update(layout, context, p) -> None:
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


from .joint_show import ARROW_SETTINGS, draw_settings as _arrows    # noqa: E402 - prep 0585f: declared there


def draw_joint_arrows(layout, context, p) -> None:
    """Kept for ui_motion's Joint arrows fold: the section of joint_show.py (one source)."""
    _arrows(layout, context, p)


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


def _look(layout, context, p) -> None:
    from . import modes
    col = layout.column()
    col.label(text="Look", icon="SHADING_SOLID")               # task 0549b: Dark · Fresing Light · Follow Windows
    modes.draw_row(col, context)
    ui.hint(col, context, "Kept for you, never in a project. The plain Blender of this install keeps the look you "
                          "had last when it starts next")


def _app_colour(layout, context, p) -> None:
    from ..core import colours as C
    from . import app_colour, ui_colours
    a = app_colour.app(p)
    s = ui_colours.palette().app                               # task 0549b: the shades on the look in use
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


def _highlight(layout, context, p) -> None:
    from ..core import colours as C
    from . import app_colour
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


def _part_show(layout, context, p) -> None:
    draw_part_show(layout, context, p)                         # task 0476a


def _blender_switch(layout, context, p) -> None:
    draw_blender_switch(layout, context)                       # task 0647


def _colours_back(layout, context, p) -> None:
    from . import app_colour
    col = layout.column()
    row = col.row()
    row.enabled = not app_colour.is_back(p)
    row.operator("fresing.colours_back", text=app_colour.back_title(), icon="LOOP_BACK")
    ui.hint(col, context, MEANING_LINE)
    ui.hint(col, context, "Your colours are kept for you, never in a project: renders, videos and the web 3D page "
                          "use the brand kit's colours")


def _one(fn):
    """A section that draws a whole page with today's function (layout, context)."""
    def draw(layout, context, p):
        fn(layout, context)
    draw.__name__ = fn.__name__
    return draw


# ---------------------------------------------------------------------------
# Pages and sections (prep 0585f): the window's tabs, and the sections still drawn from this file. A feature adds
# its own section in its own module (``SETTINGS_SECTIONS``); see core/settings_pages.py.
# ---------------------------------------------------------------------------

SETTINGS_PAGES = (
    Page("general", "General", "PREFERENCES", 10),
    Page("locations", "Locations", "FILE_FOLDER", 20, needs_prefs=False),      # task 0272
    Page("exports", "Exports", "EXPORT", 30, needs_prefs=False),               # task 0272
    Page("materials", "Materials", "MATERIAL", 40, needs_prefs=False),         # task 0273
    Page("assets", "Assets", "ASSET_MANAGER", 50, needs_prefs=False),          # task 0357
    Page("panel", "Side panel", "MENU_PANEL", 60),
    Page("colours", "Look", "COLOR", 70, gap="line"),    # task 0477a; 0549b: titled "Look", the key stays "colours"
    Page("units", "Units", "DRIVER_DISTANCE", 80, needs_prefs=False),          # task 0536b
    Page("keys", "Keys", "KEYINGSET", 90, needs_prefs=False),                  # task 0295
    Page("lessons", "Lessons", "LIGHT", 100),
    Page("backups", "Backups", "FILE_BACKUP", 110),
    Page("updates", "Updates", "FILE_REFRESH", 120),
    Page("usage", "My usage", "TIME", 130, needs_prefs=False),
    Page("about", "About", "INFO", 140, needs_prefs=False),
)

SETTINGS_SECTIONS = (
    Section("general", "general", 10, _general),
    Section("general", "text_size", 20, _text_size),
    Section("general", "view", 30, _view),
    # 40: import (import_settings.py, prep 0585f)
    Section("general", "gpu", 50, _gpu),
    # 60: render pace (render_pace.py, prep 0585f)
    Section("general", "own_gear", 70, draw_own_gear),
    Section("locations", "locations", 10, _one(draw_locations)),
    Section("exports", "exports", 10, _one(draw_exports)),
    Section("materials", "materials", 10, _one(draw_materials)),
    Section("assets", "assets", 10, _one(draw_assets)),
    Section("panel", "sections", 10, _side_sections),
    Section("panel", "side_look", 20, _side_look, gap=""),
    Section("panel", "switches", 30, _panel_switches),
    Section("colours", "look", 10, _look),
    Section("colours", "app_colour", 20, _app_colour),
    Section("colours", "highlight", 30, _highlight),
    # 40: joint arrows (joint_show.py)
    Section("colours", "part_show", 50, _part_show),
    Section("colours", "blender_switch", 60, _blender_switch),
    Section("colours", "back", 70, _colours_back),
    Section("units", "units", 10, _one(draw_units)),
    Section("keys", "keys", 10, _one(draw_keys)),
    Section("lessons", "lessons", 10, _lessons),
    Section("backups", "backups", 10, _backups),
    Section("updates", "updates", 10, _updates),
    Section("updates", "assets_pack", 20, _assets_update, gap=""),
    Section("usage", "usage", 10, _one(draw_usage)),
    Section("about", "about", 10, _one(draw_about)),
)

_DECLARES = re.compile(r"^SETTINGS_(SECTIONS|PAGES)\s*[:=]", re.M)
_FOUND: dict = {"pages": None, "sections": None}


def _modules() -> list:
    """Every module of blender/ whose text declares SETTINGS_SECTIONS or SETTINGS_PAGES, by name (as registry.py)."""
    folder = os.path.dirname(os.path.abspath(__file__))
    out = []
    for entry in sorted(os.listdir(folder)):
        if not entry.endswith(".py") or entry.startswith("_"):
            continue
        try:
            with open(os.path.join(folder, entry), encoding="utf-8") as f:
                if _DECLARES.search(f.read()):
                    out.append(entry[:-3])
        except OSError:
            continue
    return out


def _find() -> None:
    pages, sections = [], []
    for name in _modules():
        mod = importlib.import_module(f"{__package__}.{name}")
        pages += list(getattr(mod, "SETTINGS_PAGES", ()) or ())
        sections += list(getattr(mod, "SETTINGS_SECTIONS", ()) or ())
    bad = SP.problems(pages, sections)
    if bad:
        raise RuntimeError("Fresing Settings: " + "; ".join(bad))
    _FOUND["pages"] = SP.ordered(pages)
    _FOUND["sections"] = SP.ordered(sections)


def pages() -> list:
    if _FOUND["pages"] is None:
        _find()
    return _FOUND["pages"]


def sections(page: str) -> list:
    if _FOUND["sections"] is None:
        _find()
    return [s for s in _FOUND["sections"] if s.page == page]


def draw_page(layout, context, key: str) -> None:
    page = next((pg for pg in pages() if pg.key == key), None)
    p = _prefs()
    if page is None:
        return
    if page.needs_prefs and p is None:
        return _no_prefs(layout)
    for i, sec in enumerate(sections(key)):
        gap = page.gap if sec.gap is None else sec.gap
        if i and gap == "separator":
            layout.separator()
        elif i and gap == "line":
            ui.gap(layout, line=True)
        sec.draw(layout, context, p)


def _page_draw(key):
    def draw(layout, context):
        draw_page(layout, context, key)
    return draw


def draw_colours(layout, context) -> None:
    draw_page(layout, context, "colours")


def tabs() -> tuple:
    """Today's TABS: (key, title, icon, draw) per page, in order."""
    return tuple((pg.key, pg.title, pg.icon, _page_draw(pg.key)) for pg in pages())


def __getattr__(name):                   # ``ui_settings.TABS`` / ``KEYS`` as before, worked out at first use
    if name == "TABS":
        return tabs()
    if name == "KEYS":
        return tuple(pg.key for pg in pages())
    raise AttributeError(name)


DEFAULT = "general"


def tab(key: str):
    """The entry of a tab (key, title, icon, draw), or None."""
    return next((t for t in tabs() if t[0] == key), None)


def current() -> str:
    """The tab the window shows: the last one picked (kept in the preferences), else General."""
    p = _prefs()
    key = getattr(p, "settings_tab", "") if p is not None else ""
    return key if key in {pg.key for pg in pages()} else DEFAULT


def chars(context) -> int:
    """About how many characters fit on a line of the window's panel."""
    region = getattr(context, "region", None)
    scale = context.preferences.system.ui_scale or 1.0
    return max(30, int((getattr(region, "width", 300) or 300) / scale / 6.5))


def per_row(width_px: float, scale: float) -> int:
    """How many tab buttons fit on one row of a panel ``width_px`` wide: all of them when the window is wide enough
    (about 86 px each at UI scale 1), else fewer – the tabs then wrap to a second row."""
    each = 86 * (scale or 1.0)
    return max(2, min(len(pages()), int(max(width_px - 20 * (scale or 1.0), 0) // each)))


def draw_tab_row(layout, context, key: str) -> None:
    region = getattr(context, "region", None)
    n = per_row(getattr(region, "width", 600) or 600, context.preferences.system.ui_scale or 1.0)
    col = layout.column(align=True)
    tabs_ = tabs()
    for i, (k, title, icon, _draw) in enumerate(tabs_):
        if i % n == 0:
            row = col.row(align=True)
            row.scale_y = 1.2
        row.operator("fresing.settings_tab", text=title, depress=(k == key)).tab = k
    if len(tabs_) % n:
        for _ in range(n - len(tabs_) % n):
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
    for key, _title, _icon, draw in tabs():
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
