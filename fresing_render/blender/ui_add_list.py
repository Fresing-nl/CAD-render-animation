"""**Add to the animation** (task 0856b): the list in the left panel, **Add ▾** in the time line's header and **Add here
▸** in its right-click menu – one list (``ops_key_states.groups``), three places.

The panel stays still: the moment and what came of the last click stand in lines that are always there at the top, the
clicked row gets a tick or a warning sign in a place that is always kept (its tooltip is the whole text).
"""

from __future__ import annotations

import textwrap

import bpy
from bpy.props import PointerProperty, StringProperty

from ..core import anim_bars as core
from . import anim_bars, ops_add_drag, ops_key_states as K, panels, ui
from .ui_left import LeftPanel

LINES = 3                    # the lines kept for what came of a click
MENU_ROWS = 40               # a menu scrolls, but has no search field
HINT = "Drag a row onto the time line – or click there for the moment, then the row"
HINT_PLAYS = "The film plays: stop it (Space) to drag a row onto the time line"


def _find(text: str):
    return StringProperty(name="Search", options={"TEXTEDIT_UPDATE", "SKIP_SAVE"},
                          description=f"Type a part of the name: only the {text} with it are listed")


class FRAddFind(bpy.types.PropertyGroup):
    """What is typed in the search field of each group (this session only)."""
    pose: _find("poses")
    camera: _find("cameras")
    view: _find("exploded views")
    lead: _find("lead motions and stops")
    joint: _find("joints")
    weather: _find("weathers")
    scene: _find("saved scenes")
    shown: _find("visibility sets")
    label: _find("labels")
    film: _find("pictures, cards and music")


def shown(context) -> bool:
    """A project with a machine, not in the Client view."""
    from . import workspaces
    scene = context.scene
    if scene is None or getattr(scene, "fresing", None) is None or workspaces.locked(scene):
        return False
    return bool(scene.fresing.model_count or len(scene.fresing.animations))


def _button(row, r, at: float, text: str, icon: str = "NONE", more: str | None = None, held: tuple | None = None):
    """``held``: the row a drag holds now (``ops_add_drag.held_row``)."""
    if held is not None and held == (r.kind, r.name, r.more if more is None else more):
        return row.operator("fresing.key_held", text=text, icon=icon, depress=True)
    op = row.operator("fresing.key_add", text=text, icon=icon)
    op.kind, op.name, op.more, op.at = r.kind, r.name, r.more if more is None else more, at
    return op


class FRESING_OT_key_said(bpy.types.Operator):
    """What came of the last click"""

    bl_idname = "fresing.key_said"
    bl_label = "What came of it"
    bl_options = {"INTERNAL"}

    @classmethod
    def description(cls, context, _p):
        return K.SAID.get("text") or cls.__doc__

    def execute(self, context):
        if K.SAID.get("text"):
            self.report({"INFO"}, K.SAID["text"])
        return {"FINISHED"}


def _mark(row, said: dict, key: tuple, region, r) -> None:
    """The small place at a row's end: how the last click on it went; empty on every other row. (Task 0856d: a drag finds
    the row by it.)"""
    sub = row.row(align=True)
    if said.get("row", (None,))[:2] == key[:2] and said["row"][2] in key[2:]:
        sub.alert = not said["ok"]
        sub.operator("fresing.key_said", text="", emboss=False,
                     **ops_add_drag.mark_kw(region, r, "CHECKMARK" if said["ok"] else "ERROR"))
    else:
        sub.label(text="", **ops_add_drag.mark_kw(region, r, "BLANK1"))


def draw_said(layout, context, said: dict) -> None:
    """Always ``LINES`` lines: what came of the last click, else how it works."""
    screen = context.screen
    text = said.get("text") or (HINT_PLAYS if screen is not None and screen.is_animation_playing else HINT)
    width = max(12, ui._chars_per_line(context, 22))
    lines = textwrap.wrap(text, width)
    if len(lines) > LINES:
        lines = [*lines[:LINES - 1], lines[LINES - 1][:max(1, width - 1)].rstrip() + "…"]
    col = layout.column(align=True)
    col.alert = bool(said) and not said["ok"]
    col.active = bool(said)
    icon = "INFO" if not said else "CHECKMARK" if said["ok"] else "ERROR"
    for i in range(LINES):
        col.label(text=lines[i] if i < len(lines) else "", icon=icon if i == 0 else "BLANK1")


def draw_group(layout, context, g, said: dict) -> None:
    if not g.rows:
        ui.hint(layout, context, g.empty, inset=12)
        return
    rows, left = g.rows, 0
    if len(rows) > K.SHORT:
        find = context.window_manager.fresing_add_find
        layout.prop(find, g.key, text="", icon="VIEWZOOM")
        rows, left = K.found(rows, getattr(find, g.key))
    col, held = layout.column(align=True), ops_add_drag.held_row(context.region)
    for r in rows:
        row = col.row(align=True)
        if r.inset:
            row.separator(factor=2.0)
        both = row.split(factor=ops_add_drag.D.SPLIT, align=True) if r.side else row
        _button(both, r, K.PLAYHEAD, r.text, r.icon, held=held)
        if r.side:
            _button(both, r, K.PLAYHEAD, r.side[0], more=r.side[1], held=held)
        _mark(row, said, (*r.key, *r.side[1:]), context.region, r)
    if not rows:
        ui.hint(layout, context, "Nothing with that name", inset=12)
    elif left:
        ui.hint(layout, context, f"{left} more: type a part of the name", inset=12)
    if g.empty:
        ui.hint(layout, context, g.empty, inset=12)


class FRESING_PT_add_list(LeftPanel, bpy.types.Panel):
    bl_label = "Add to the animation"
    bl_order = 0
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return shown(context)

    def draw_header(self, context):
        self.layout.label(icon="KEYFRAME_HLT")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        said = K.said(scene)
        ops_add_drag.start_list(context.region)
        layout.label(text=f"At the playhead: {core.short(K.playhead(scene))}", icon="TIME")
        draw_said(layout, context, said)
        for g in K.groups(scene, context.active_object if context.selected_objects else None):
            n = len(g.rows)
            body = ui.fold(layout, f"fr_add_{g.key}", g.title, closed=g.closed, state=str(n) if n else "none")
            if body is not None:
                draw_group(body, context, g, said)


# ---------------------------------------------------------------------------
# the same list as menus on the time line
# ---------------------------------------------------------------------------

_AT = [K.PLAYHEAD]           # the moment of the menu that is open: its sub-menus have no way to be told


def _groups_of(context) -> list:
    return K.groups(context.scene, context.active_object if context.selected_objects else None)


def _draw_groups(layout, context) -> None:
    for g in _groups_of(context):
        layout.menu(f"FRESING_MT_add_{g.key}", text=g.title, icon=g.icon)


class FRESING_MT_add_head(bpy.types.Menu):
    """Puts a pose, a camera, an exploded view … on the time line at the playhead"""
    bl_idname = "FRESING_MT_add_head"
    bl_label = "Add to the animation"

    def draw(self, context):
        _AT[0] = K.PLAYHEAD
        self.layout.label(text=f"At the playhead: {core.short(K.playhead(context.scene))}", icon="TIME")
        _draw_groups(self.layout, context)


class FRESING_MT_add_here(bpy.types.Menu):
    """Puts a pose, a camera, an exploded view … on the time line where you clicked"""
    bl_idname = "FRESING_MT_add_here"
    bl_label = "Add here"

    def draw(self, context):
        _AT[0] = K.PLACE["t"] if K.PLACE["t"] is not None else K.PLAYHEAD
        _draw_groups(self.layout, context)


def _draw_rows(self, context) -> None:
    layout = self.layout
    g = next((g for g in _groups_of(context) if g.key == self.group), None)
    if g is None:
        return
    for r in g.rows[:MENU_ROWS]:
        _button(layout, r, _AT[0], f"      {r.text}" if r.inset else r.text, r.icon)
        if r.side:
            _button(layout, r, _AT[0], f"{r.text} – {r.side[0].lower()}", r.icon, more=r.side[1])
    if len(g.rows) > MENU_ROWS:
        layout.label(text=f"{len(g.rows) - MENU_ROWS} more: Add to the animation in the left panel")
    if g.empty and len(g.rows) < 2:
        layout.label(text=g.empty, icon="INFO")


GROUP_MENUS = tuple(type(f"FRESING_MT_add_{key}", (bpy.types.Menu,),
                         {"bl_idname": f"FRESING_MT_add_{key}", "bl_label": title, "group": key, "draw": _draw_rows,
                          "__module__": __name__, "__doc__": f"{title} to put on the time line"})
                    for key, title in (("pose", "Poses"), ("camera", "Cameras"), ("view", "Exploded views"),
                                       ("lead", "Lead motions"), ("joint", "Selected part"), ("weather", "Weather"),
                                       ("scene", "Saved scenes"), ("shown", "Visibility sets"), ("label", "Labels"),
                                       ("film", "Cards and music")))


def _header(self, context) -> None:
    """Beside View and Marker: the header's right end is cut off at 200 % text size."""
    if anim_bars.is_timeline(context.area) and shown(context):
        self.layout.menu("FRESING_MT_add_head", text="Add")


def _context_menu(self, context) -> None:
    if not anim_bars.is_timeline(context.area) or not shown(context):
        return
    t = K.PLACE["t"]
    self.layout.menu("FRESING_MT_add_here", icon="ADD",
                     text=f"Add here ({core.short(t)})" if t is not None else "Add at the playhead")
    self.layout.separator()


CLASSES = (FRAddFind, FRESING_OT_key_said, FRESING_PT_add_list, FRESING_MT_add_head, FRESING_MT_add_here, *GROUP_MENUS)
_ON = [False]


def register() -> None:
    if _ON[0]:
        return
    _ON[0] = True
    bpy.types.WindowManager.fresing_add_find = PointerProperty(type=FRAddFind)
    bpy.types.DOPESHEET_MT_editor_menus.append(_header)
    bpy.types.DOPESHEET_MT_context_menu.prepend(_context_menu)


def unregister() -> None:
    if not _ON[0]:
        return
    _ON[0] = False
    bpy.types.DOPESHEET_MT_context_menu.remove(_context_menu)
    bpy.types.DOPESHEET_MT_editor_menus.remove(_header)
    del bpy.types.WindowManager.fresing_add_find
