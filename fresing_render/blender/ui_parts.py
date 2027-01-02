"""2 Structure > Parts library (task 0859b): Add a part…, the last used ones as pictures, and the box of the part that is selected –
one text for its size, what there is to say about it (a place that is always there), all its settings in a fold, what it is fixed
to and whether it turns. The work is in ``ops_parts``."""
from __future__ import annotations

import textwrap

import bpy

from . import build, keep_open, lock, ops_parts as O, ops_parts_own as OWN, parts, parts_drives as D
from ..core import part_hand as H, parts as core
from .ui import _Panel, _chars_per_line, big, fold, gap, header_status, hint, missing, steps, wrap

PANEL = "FRESING_PT_parts"


def strip(layout, context) -> None:
    from . import ui_asset_picker
    ui_asset_picker.draw_strip(layout, context, "part")


def note_rows(layout, context, text: str, rows: int = 2) -> None:
    """Always ``rows`` lines, whatever there is to say: nothing under it moves. The whole text is the tooltip of the i."""
    lines = textwrap.wrap(text, max(10, _chars_per_line(context, 44)))
    if len(lines) > rows:
        lines = [*lines[:rows - 1], lines[rows - 1] + " …"]
    row = layout.row(align=True)
    col = row.column(align=True)
    col.active = bool(text)
    for i in range(rows):
        col.label(text=lines[i] if i < len(lines) else "")
    row.operator("fresing.part_note", text="", icon="INFO", emboss=False).text = text


def box(layout, context, root) -> None:
    """The box of the selected part."""
    b = layout.box()
    name = root.get(build.PROP_NAME, root.name)
    try:
        kind, s = O.now(root)
    except parts.PartError as exc:                                       # from a newer app: it stays as it is
        b.label(text=name, icon="TOOL_SETTINGS")
        wrap(b, context, str(exc), icon="ERROR", alert=True)
        return
    row = b.row(align=True)
    row.label(text=name if name.startswith(kind.label) else f"{name} ({kind.label.lower()})", icon="TOOL_SETTINGS")
    row.operator("fresing.part_remove", text="", icon="TRASH")
    wm = context.window_manager
    row = b.row()
    row.scale_y = 1.2
    row.prop(wm, "fr_part_text", text="")
    note_rows(b, context, core.say(OWN.new_shape(root), O.said(root)) or f"Type a size, for example {' or '.join(kind.tries[:2])}")
    row = b.row(align=True)
    row.operator("fresing.part_anyway", text=H.anyway(kind, s, O.wanted(root)))
    if parts.is_old(root):
        row.operator("fresing.part_new_shape", icon="FILE_REFRESH")
    body = fold(layout, "fr_part_sizes", "All sizes", icon="DRIVER_DISTANCE", state=kind.set)
    if body is not None:
        col = body.column(align=True)
        col.use_property_split = True
        col.use_property_decorate = False
        st = getattr(wm, f"fr_part_{kind.id}", None)
        for key in O.fields(kind) if st is not None else ():
            col.prop(st, key)
    gap(layout)
    col = layout.column(align=True)
    on = parts.host(root)
    row = col.row(align=True)
    cyl = D.cylinder_of(context.scene, root)
    if cyl is not None:
        row.label(text=f"Pushes: {cyl.name}", icon="LINKED")
    elif on is None:
        row.label(text="Free", icon="UNLINKED")
        row.operator("fresing.part_fix")
    else:
        row.label(text=f"On {on.get(build.PROP_NAME, on.name)}", icon="LINKED")
        row.operator("fresing.part_let_go")
    if hasattr(kind, "pins"):
        r = col.row(align=True)
        r.enabled = cyl is None
        r.operator("fresing.part_cylinder", icon="CON_STRETCHTO")
    elif kind.joints(s):
        on_ = bool(parts.turns(context.scene, root))
        big(col, "fresing.part_turn", "Take its joints away" if on_ else "Make it turn", "X" if on_ else "FILE_REFRESH")
    gap(layout)
    OWN.rows(layout, root)


class FRESING_PT_parts(_Panel, bpy.types.Panel):
    bl_label = "Parts library"
    bl_parent_id = "FRESING_PT_structure"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="TOOL_SETTINGS")

    def draw_header_preset(self, context):
        from . import panel_cache
        n = sum(1 for r in panel_cache.model_roots(context.scene) if parts.TAG in r)
        header_status(self.layout, str(n) if n else "none")

    def draw(self, context):
        layout = self.layout
        if lock.ON[0]:
            missing(layout, context, lock.MESSAGE, icon="LOCKED")
            return
        root = O.selected(context)
        steps(layout, context, ["Pick a part: it hangs on your mouse. Type a size at any moment",
                                "Click where it goes: a face, a shaft or a hole (it takes the hole's size)",
                                "Select it later to change it: type its size here, or pull a green arrow in the 3D view"],
              key="fr_how_parts", used=root is not None)
        big(layout, "fresing.materials", "Add a part…", "ADD").tab = "PARTS"
        strip(layout, context)
        keep_open.tick(layout)
        gap(layout)
        if root is None:
            hint(layout, context, "Click a part of the library in the 3D view to change its size here")
        else:
            box(layout, context, root)


CLASSES = (FRESING_PT_parts,)
