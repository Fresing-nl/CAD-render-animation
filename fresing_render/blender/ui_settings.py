"""The Fresing Settings window's panel (task 0271): a row of tabs along the top, one page of settings under it.

The window itself is ops_settings.py (made like an output window of Make: ``ops_setup.open_window`` with the screen
mark ``fr_settings``); ``FRESING_PT_settings_window`` draws in the window's **toolbar region** – the region of 0260's
left panel –, made as wide as the window, with the side panel, header, overlays and Blender's tool buttons off there
(the owner's check of 21 Nov: no tabs, no 3D view, no headers – a side panel always draws a tab strip, even for one
panel).

**The pages** (task 0585f) are ``Page``s, their bodies ``Section``s (``core/settings_pages.py``), found in every
module of ``blender/`` with a line ``SETTINGS_PAGES =`` / ``SETTINGS_SECTIONS =`` (``registry.declaring``: the texts are
read once a start). A feature adds its rows in its OWN module –
``SETTINGS_SECTIONS = (Section("general", "import", 40, draw_settings),)`` at a free order between its neighbours – and
its preferences there too (``PREFS``, ``prefs.gather``): no edit of this file or ``prefs.py``. ``draw_page`` draws a page:
its sections in order, the page's gap between them (General and most pages ``separator``, Look ``line``) unless a section
says its own (``""`` = none). ``TABS`` / ``KEYS`` / ``tab()`` / ``draw_all`` / ``draw_general`` / ``draw_colours`` /
``draw_joint_arrows`` / ``ARROW_SETTINGS`` give the same answers as before 0585f (the tour, the PC check and tests ask
them). ``tools/settings_rows.py`` writes every row every tab draws – the proof a move changed nothing.
"""

from __future__ import annotations

import importlib

import bpy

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


def draw_general(layout, context) -> None:
    """Settings > General (kept as a name: the tour and tests call it)."""
    draw_page(layout, context, "general")


def _general(layout, context, p) -> None:
    from . import prefs
    prefs.draw_general(layout, p)


def draw_own_gear(layout, context, p) -> None:
    from . import own_gear
    own_gear.draw_settings(layout, context, p)


def draw_text_size(layout, context) -> None:
    from . import view_start
    view_start.draw_settings(layout, context, None)


def draw_view(layout, context, p) -> None:
    from . import view_nav
    view_nav.draw_settings(layout, context, p)


def draw_import(layout, context, p) -> None:
    from . import import_settings
    import_settings.draw_settings(layout, context, p)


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


def draw_joint_arrows(layout, context, p) -> None:
    """Task 0502: the joint arrows' six settings (drawn by ``joint_show.draw_settings``: one source, also for 4 Motion)."""
    from . import joint_show
    joint_show.draw_settings(layout, context, p)


def draw_part_show(layout, context, p) -> None:
    from . import part_show
    part_show.draw_settings(layout, context, p)


def draw_blender_switch(layout, context) -> None:
    from . import blender_switch
    blender_switch.draw_settings(layout, context, None)


def draw_colours(layout, context) -> None:
    """Settings > Look (key "colours"; kept as a name)."""
    draw_page(layout, context, "colours")


def _one(draw):
    """A page drawn by one function ``draw(layout, context)`` as its only section."""
    def section(layout, context, p):
        draw(layout, context)
    return section


def _lazy(module: str, name: str):
    """A section drawn by ``<module>.<name>(layout, context, p)``, imported at the first draw."""
    def section(layout, context, p):
        getattr(importlib.import_module(f"{__package__}.{module}"), name)(layout, context, p)
    return section


# ---------------------------------------------------------------------------------------------------------------------
# The pages (keys are kept in the settings file: never rename one) and the sections still drawn here. The General and
# Look pages' sections live in their feature modules (task 0585f); their numbers are named below so the gaps are seen.
# ---------------------------------------------------------------------------------------------------------------------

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
    Section("general", "general", 10, _general),     # template, rule set, workspace, project name, hover (prefs.py)
    # general 20 text_size (view_start) · 30 view (view_nav) · 40 import (import_settings) · 50 gpu (gpu_choice)
    #         60 render_pace (render_pace) · 65 render_server (ui_server) · 70 own_gear (own_gear)
    Section("locations", "locations", 10, _one(draw_locations)),
    Section("exports", "exports", 10, _one(draw_exports)),
    Section("materials", "materials", 10, _one(draw_materials)),
    Section("assets", "assets", 10, _one(draw_assets)),
    Section("panel", "sections", 10, _side_sections),
    Section("panel", "side_look", 20, _side_look, gap=""),
    Section("panel", "switches", 30, _panel_switches),
    # colours 10 look (modes) · 20 app_colour, 30 highlight (app_colour) · 40 joint_arrows (joint_show)
    #         50 part_show (part_show) · 60 blender_switch (blender_switch) · 70 back (app_colour)
    Section("units", "units", 10, _one(draw_units)),
    Section("keys", "keys", 10, _one(draw_keys)),
    # lessons 10 lessons (highlight)
    Section("backups", "backups", 10, _backups),
    Section("updates", "updates", 10, _updates),
    Section("updates", "assets_pack", 20, _assets_update, gap=""),
    Section("usage", "usage", 10, _one(draw_usage)),
    Section("about", "about", 10, _one(draw_about)),
)

_DECLARES = r"^SETTINGS_(SECTIONS|PAGES)\s*[:=]"
_FOUND: dict = {"pages": None, "sections": None}


def _modules() -> list:
    """Every module of blender/ whose text declares SETTINGS_SECTIONS or SETTINGS_PAGES (``registry.declaring``)."""
    from . import registry
    return registry.declaring(_DECLARES)


def _find() -> None:
    pages_, sections_ = [], []
    for name in _modules():
        mod = importlib.import_module(f"{__package__}.{name}")
        pages_ += list(getattr(mod, "SETTINGS_PAGES", ()) or ())
        sections_ += list(getattr(mod, "SETTINGS_SECTIONS", ()) or ())
    bad = SP.problems(pages_, sections_)
    if bad:
        raise RuntimeError("Fresing Settings: " + "; ".join(bad))
    _FOUND["pages"] = SP.ordered(pages_)
    _FOUND["sections"] = SP.ordered(sections_)


def forget() -> None:
    """Find the pages and sections again at the next draw (tests)."""
    _FOUND.update(pages=None, sections=None)


def pages() -> list:
    """Every page, in order."""
    if _FOUND["pages"] is None:
        _find()
    return _FOUND["pages"]


def sections(page: str) -> list:
    """The sections of a page, in order."""
    if _FOUND["sections"] is None:
        _find()
    return [s for s in _FOUND["sections"] if s.page == page]


def draw_page(layout, context, key: str) -> None:
    """One page: its sections in order, the gap between them; no preferences on a page that needs them: one line."""
    page = next((pg for pg in pages() if pg.key == key), None)
    if page is None:
        return
    p = _prefs()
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
    draw.__name__ = f"draw_page_{key}"
    return draw


def tabs() -> tuple:
    """(key, title, icon, draw) per page, in order – what ``TABS`` was before task 0585f."""
    return tuple((pg.key, pg.title, pg.icon, _page_draw(pg.key)) for pg in pages())


def __getattr__(name):                 # ``ui_settings.TABS`` / ``KEYS`` / ``ARROW_SETTINGS`` as before, at first use
    if name == "TABS":
        return tabs()
    if name == "KEYS":
        return tuple(pg.key for pg in pages())
    if name == "ARROW_SETTINGS":
        from . import joint_show
        return joint_show.ARROW_SETTINGS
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
    all_ = pages()
    for i, pg in enumerate(all_):
        if i % n == 0:
            row = col.row(align=True)
            row.scale_y = 1.2
        row.operator("fresing.settings_tab", text=pg.title, depress=(pg.key == key)).tab = pg.key
    if len(all_) % n:
        for _ in range(n - len(all_) % n):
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
