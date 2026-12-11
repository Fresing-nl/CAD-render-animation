"""The zoom icon on a list's clicked row (task 0476c, study 0476: "a Zoom button, never zoom on a click").

Blender calls a list's index setter only when the row *changes*, so after the picture of a row has gone (Esc, a click
in the view) a click on the same row does nothing. The icon on the **active row** shows its parts again and zooms the
3D view to them. It sits at the right end of the row, in every list of ``part_rows.ROWS``. Never changes the model.

One place draws all of them: ``install(classes)`` wraps ``draw_item`` of every Fresing list class before it is
registered; the row's key comes from the owner class + index property of the list, so no ``ui_*.py`` needs a line.
"""
from __future__ import annotations

import bpy
from bpy.props import StringProperty

from . import part_rows

_BY_INDEX = {(r.owner, r.index): r.key for r in part_rows.ROWS}


def key_of(active_data, active_propname: str) -> str:
    """The ``part_rows`` key of the list drawn from ``active_data`` / ``active_propname`` ('' = not in the table)."""
    try:
        return _BY_INDEX.get((active_data.bl_rna.identifier, active_propname), "")
    except (AttributeError, ReferenceError):
        return ""


def draw_icon(layout, active_data, active_propname: str, index: int) -> bool:
    """Draw the zoom icon when row ``index`` is the list's active one. True when drawn."""
    key = key_of(active_data, active_propname)
    if not key:
        return False
    try:
        if getattr(active_data, active_propname) != index:
            return False
        kind, name, path = part_rows._address(active_data)
    except (AttributeError, ReferenceError, TypeError):
        return False
    if not kind:
        return False
    op = layout.operator("fresing.part_zoom", text="", icon="ZOOM_SELECTED", emboss=False)
    op.key, op.id_kind, op.id_name, op.path = key, kind, name, path
    return True


class FRESING_OT_part_zoom(bpy.types.Operator):
    """Shows the parts of this row in the 3D view again and zooms the view to them. Press Esc to end the picture"""

    bl_idname = "fresing.part_zoom"
    fr_client_view = "the zoom icon on a list row shows and frames, changes nothing (task 0476c)"
    bl_label = "Show these parts and zoom to them"
    bl_description = "Show these parts and zoom to them. Esc ends the picture"
    bl_options = {"INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    id_kind: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    id_name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    path: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import context_menu
        owner = part_rows._resolve((self.id_kind, self.id_name, self.path))
        if owner is None or self.key not in part_rows.BY_KEY:
            return {"CANCELLED"}
        scene = context.scene
        r = part_rows.BY_KEY[self.key]
        i = getattr(owner, r.index)
        coll = getattr(owner, r.coll)
        if not (0 <= i < len(coll)):
            return {"CANCELLED"}
        got = part_rows.parts_of(scene, self.key, coll[i], i)
        objs = got["main"] + got["riders"]
        if not objs:
            self.report({"INFO"}, "This row has no parts in the model")
            return {"CANCELLED"}
        part_rows.show_row(scene, self.key, owner)
        if not context_menu.frame(context, objs):
            self.report({"INFO"}, "These parts are hidden – nothing to zoom to")
        return {"FINISHED"}


def _wrap(cls) -> None:
    if cls.__dict__.get("_fr_zoom"):
        return
    cls._fr_zoom = True
    orig = cls.draw_item

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0, *a, **k):
        orig(self, context, layout, data, item, icon, active_data, active_propname, index, *a, **k)
        if active_data is not None and active_propname:
            draw_icon(layout, active_data, active_propname, index)

    cls.draw_item = draw_item


def install(classes) -> None:
    """Run once over the classes before they are registered: every list of the table gets the icon on its active row."""
    for cls in classes:
        if isinstance(cls, type) and issubclass(cls, bpy.types.UIList) and "draw_item" in cls.__dict__:
            _wrap(cls)


CLASSES = (FRESING_OT_part_zoom,)
