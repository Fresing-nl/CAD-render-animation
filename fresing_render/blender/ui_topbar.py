"""The "Fresing" menu in Blender's top bar (task 0199): the one place to find the app's own things.

It sits after Help. Both drawings of the top bar's left part – Blender's own (Full access) and lock.py's without the
workspace tabs (every other workspace, the Client view) – draw ``TOPBAR_MT_editor_menus``, so one line appended to that
menu shows it everywhere without replacing either drawing.

Task 0279: the Fr mark stands in place of Blender's logo at the very left. Blender's ``TOPBAR_MT_editor_menus.draw``
draws its logo menu first; only that entry of the menu's draw list is swapped (appended functions such as the Fresing
menu stay) for ``_draw_editor_menus``, which runs Blender's own draw through a layout that turns its one
``TOPBAR_MT_blender`` line into the Fr mark's menu – so File, Edit, Render, Window, Help stay Blender's. Blender's logo
menu itself is the "Blender" submenu, unchanged. Unregister puts Blender's draw back.
"""

from __future__ import annotations

import os

import bpy

from . import blender_switch

MENU = "TOPBAR_MT_fresing"
MARK_MENU = "TOPBAR_MT_fresing_mark"
MARK_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "brand",
                         "fresing-render-mark_reversed_128px.png")
MARK_FILES = {"reversed": MARK_FILE,                     # task 0549a: the mark that reads on the top bar in use
              "colour": MARK_FILE.replace("_reversed_", "_colour_")}
_PREVIEWS: dict = {}
_SWAP: list = []            # [(Blender's own draw, ours)] while swapped
DRAWN = {"mark": 0, "icon": 0, "menu": 0}   # how often the Fr mark was drawn, and with which icon (tests)


def _has(idname: str) -> bool:
    """Is this operator registered? (``bpy.ops`` makes a wrapper for any name; its type says.)"""
    area, _, name = idname.partition(".")
    try:
        getattr(getattr(bpy.ops, area), name).get_rna_type()
        return True
    except (AttributeError, KeyError, RuntimeError):
        return False


def _op(layout, idname: str, **kw):
    """An operator line; a line whose operator is not there (the user guide without the app template) is left out."""
    try:
        return layout.operator(idname, **kw)
    except Exception:  # noqa: BLE001
        return None


class TOPBAR_MT_fresing(bpy.types.Menu):
    bl_label = "Fresing"
    bl_idname = MENU

    def draw(self, context):
        from . import ops_demo
        layout = self.layout
        layout.operator_context = "INVOKE_DEFAULT"
        layout.operator("fresing.search", text="Search…", icon="VIEWZOOM")
        layout.separator()
        layout.operator("fresing.xv_window", text="Exploded views…", icon="FULLSCREEN_EXIT")
        layout.operator("fresing.screens_window", text="Screens…", icon="FILE_MOVIE")
        layout.operator("fresing.assets_use_new", text="Use the new Fresing looks…", icon="MATERIAL")
        layout.separator()
        ops_demo.draw_make(layout)
        layout.operator("fresing.backups_window", text="Restore a backup…", icon="FILE_BACKUP")
        layout.separator()
        layout.menu("TOPBAR_MT_fresing_show", icon="MENU_PANEL")
        layout.separator()
        layout.operator("fresing.settings", text="Settings…", icon="PREFERENCES")
        layout.operator("fresing.first_setup", text="Set up again…", icon="TOOL_SETTINGS")
        layout.operator("fresing.usage_window", text="My usage…", icon="TIME")
        layout.separator()
        layout.operator("fresing.client_unlock", text="Unlock…", icon="UNLOCKED")


class TOPBAR_MT_fresing_show(bpy.types.Menu):
    bl_label = "Show"

    def draw(self, context):
        from . import editors, quiet
        layout = self.layout
        layout.operator_context = "INVOKE_DEFAULT"
        layout.operator("fresing.show_panel", text="Show the Fresing panel", icon="MENU_PANEL")
        layout.operator("fresing.blender_editors", text=editors.menu_text(), icon="PROPERTIES")
        layout.operator("fresing.blender_all", text=quiet.menu_text(context.scene), icon="BLENDER")


def learning_and_news(layout):
    """Between the template's User guide and Check for updates."""
    from . import ops_tour, welcome
    layout.operator_context = "INVOKE_DEFAULT"
    text = ops_tour.progress_text()
    if text:
        # task 0447 (B5 row 12): the entry keeps its place while the hub is made – greyed, with how far it is;
        # Cancel sits in the same row, so nothing below moves
        row = layout.row(align=True)
        sub = row.row(align=True)
        sub.enabled = False
        sub.operator("fresing.tour_take", text="Still making it – " + text.split(": ", 1)[-1], icon="TIME")
        _op(row, "fresing.tour_cancel", text="", icon="CANCEL")
    else:
        _op(layout, "fresing.tour_take", text="Open the Learning hub", icon="VIEW_CAMERA")
    _op(layout, "fresing.learn_lessons", text="Learn…", icon="LIGHT")    # task 0230: View / Show me / Build
    layout.operator("fresing.learn_window", text="My learning list…", icon="BOOKMARKS")
    layout.separator()
    pending = welcome.core.whats_new_pending(welcome.load())
    layout.operator("fresing.whats_new", text="What's new" + ("  •" if pending else ""), icon="INFO")


def _draw_in_editor_menus(self, context):
    self.layout.menu(MENU)
    window = getattr(context, "window", None)
    # Reserve room for the workspace tabs and the controls on the right, in logical pixels.
    compact = window is not None and window.width < 1600 * context.preferences.system.ui_scale
    blender_switch.keep_area(context)              # task 0647: the top bar's area, for lock._topbar_redraw
    from . import ui_lead_motions                  # task 0309: the Lead motions drop-down, right of the Fresing menu
    ui_lead_motions.draw_button(self.layout, context, compact=compact)
    from . import ui_measure                       # task 0322: the Measure drop-down, right of Lead motions
    ui_measure.draw_button(self.layout, context, compact=compact)
    self.layout.operator("fresing.maker", text="" if compact else "Surroundings", icon="HOME")
    from . import ai_level                         # task 0781: what AI may see of this project, last in the row
    ai_level.draw_button(self.layout, context, compact=compact)


def _mark_kind() -> str:
    try:
        from . import ui_colours
        return ui_colours.palette().mark
    except Exception:  # noqa: BLE001
        return "reversed"


def mark_icon() -> int:
    """The icon number of the Fr mark – the reversed (white) mark on a dark top bar, the colour mark on a light one
    (task 0549a); 0 if missing."""
    try:
        kind = _mark_kind()
        coll = _PREVIEWS.get("mark")
        if coll is None:
            from bpy.utils import previews
            coll = previews.new()
            _PREVIEWS["mark"] = coll
        if kind not in coll and os.path.isfile(MARK_FILES[kind]):
            coll.load(kind, MARK_FILES[kind], "IMAGE")
        return coll[kind].icon_id if kind in coll else 0
    except Exception:  # noqa: BLE001
        return 0


class TOPBAR_MT_fresing_mark(bpy.types.Menu):
    """Fresing Render"""

    bl_label = "Fresing Render"
    bl_idname = MARK_MENU
    bl_description = "Fresing Render: About, Fresing Settings, and Blender's own menu"

    def draw(self, context):
        DRAWN["menu"] += 1
        layout = self.layout
        layout.operator_context = "INVOKE_DEFAULT"
        _op(layout, "fresing.about", text="About Fresing Render…", icon="INFO")
        _op(layout, "fresing.settings", text="Fresing Settings…", icon="PREFERENCES")
        layout.separator()
        layout.menu("TOPBAR_MT_blender", text="Blender", icon="BLENDER")


class _MarkLayout:
    """Blender's top-bar layout, but its logo-menu line becomes the Fr mark's menu (every other call passes through)."""

    def __init__(self, layout):
        self._layout = layout

    def menu(self, menu, **kw):
        if menu == "TOPBAR_MT_blender":
            if kw.get("text", None) == "":
                icon = mark_icon()
                DRAWN["mark"] += 1
                DRAWN["icon"] = icon
                if icon:
                    return self._layout.menu(MARK_MENU, text="", icon_value=icon)
                return self._layout.menu(MARK_MENU, text="Fr")
            return self._layout.menu(MARK_MENU, text="Fresing Render")
        return self._layout.menu(menu, **kw)

    def __getattr__(self, name):
        return getattr(self._layout, name)


class _Self:
    """``self`` for Blender's draw with the wrapped layout."""

    def __init__(self, real, layout):
        self._real = real
        self.layout = layout

    def __getattr__(self, name):
        return getattr(self._real, name)


def _draw_editor_menus(self, context):
    orig = _SWAP[0][0] if _SWAP else None
    if orig is None:
        return
    orig(_Self(self, _MarkLayout(self.layout)), context)


def _own_index(funcs) -> int:
    return next((i for i, f in enumerate(funcs)
                 if getattr(f, "__qualname__", "") == "TOPBAR_MT_editor_menus.draw"), -1)


def mark_shown() -> bool:
    """Is the Fr mark drawn in place of Blender's logo? (tests, the PC check, the tour)"""
    funcs = bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize()
    return bool(_SWAP) and _SWAP[0][1] in funcs and _own_index(funcs) < 0


def _swap_mark() -> None:
    if _SWAP:
        return
    funcs = bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize()
    i = _own_index(funcs)
    if i < 0:
        print("Fresing Render: Blender's top-bar draw not found; its logo stays")
        return
    _SWAP.append((funcs[i], _draw_editor_menus))
    funcs[i] = _draw_editor_menus
    _redraw()


def _unswap_mark() -> None:
    if not _SWAP:
        return
    orig, ours = _SWAP.pop()
    funcs = bpy.types.TOPBAR_MT_editor_menus._dyn_ui_initialize()
    for i, f in enumerate(funcs):
        if f is ours:
            funcs[i] = orig
    _redraw()


def _redraw() -> None:
    try:
        from . import lock
        lock._topbar_redraw()
    except Exception:  # noqa: BLE001
        pass


CLASSES = (TOPBAR_MT_fresing, TOPBAR_MT_fresing_show, TOPBAR_MT_fresing_mark) + blender_switch.CLASSES   # task 0647: the switch's button


def _draw_export(self, context):
    """Task 0395: Full access's File > Export gets Export mesh… (the quiet File menu draws it in quiet.py)."""
    from . import ops_export_mesh
    self.layout.separator()
    ops_export_mesh.menu_line(self.layout)
    from . import ops_print_model                     # task 0871
    ops_print_model.menu_line(self.layout)


def register_handlers() -> None:
    menu = bpy.types.TOPBAR_MT_editor_menus
    menu.remove(_draw_in_editor_menus)
    menu.append(_draw_in_editor_menus)
    export = getattr(bpy.types, "TOPBAR_MT_file_export", None)
    if export is not None:
        export.remove(_draw_export)
        export.prepend(_draw_export)
    _swap_mark()                                  # task 0279: the Fr mark in place of Blender's logo
    blender_switch.register_handlers()            # task 0647: the Blender switch (only while its setting is on)


def unregister_handlers() -> None:
    blender_switch.unregister_handlers()
    bpy.types.TOPBAR_MT_editor_menus.remove(_draw_in_editor_menus)
    export = getattr(bpy.types, "TOPBAR_MT_file_export", None)
    if export is not None:
        export.remove(_draw_export)
    _unswap_mark()
    coll = _PREVIEWS.pop("mark", None)
    if coll is not None:
        from bpy.utils import previews
        previews.remove(coll)


def mark_entries() -> list:
    """The Fr mark menu's lines in order (tests, the PC check)."""
    return ["fresing.about", "fresing.settings", "TOPBAR_MT_blender"]


def entries() -> list:
    """The actual work commands, including Show, in draw order."""
    from . import quiet
    rows = quiet.lines(TOPBAR_MT_fresing.draw)
    i = rows.index("TOPBAR_MT_fresing_show")
    rows[i:i+1] = quiet.lines(TOPBAR_MT_fresing_show.draw)
    return rows


def help_entries() -> list:
    """Fresing commands in Help, including Something is wrong."""
    from . import about, apptools, quiet, updates
    from ..pccheck import ops
    return [item for draw in (updates._draw_help, ops._draw_pc_check_help, about._draw_about_help,
                              apptools.TOPBAR_MT_fresing_tools.draw)
            for item in quiet.lines(draw) if item.startswith("fresing.")]
