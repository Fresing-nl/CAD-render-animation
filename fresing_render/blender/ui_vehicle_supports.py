"""4 Motion > Carry my model: the user's model on a heavy transporter (task 0889d). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import support_picture, transporter as T, units_fields, vehicle_supports as SU
from .ops_vehicle_supports import LOADS, PIECES
from .ui import _Panel, big, gap, header_status, hint, split_props, steps, wrap

SAID = "An estimate that looks right; it is no transport plan"          # spmt.SAID


class FRESING_MT_supports_load(bpy.types.Menu):
    bl_label = "A load of our own"

    def draw(self, context):
        self.layout.operator_context = "EXEC_DEFAULT"
        for kind, title, _t, _n in LOADS:
            self.layout.operator("fresing.supports_load", text=title).kind = kind


class FRESING_MT_supports_add(bpy.types.Menu):
    bl_label = "Add a piece"

    def draw(self, context):
        self.layout.operator_context = "INVOKE_DEFAULT"
        for kind, title, _t, _n in PIECES:
            self.layout.operator("fresing.supports_add", text=title).kind = kind


class FRESING_PT_vehicle_supports(_Panel, bpy.types.Panel):
    bl_label = "Carry my model"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="PACKAGE")

    def draw_header_preset(self, context):
        n = len(SU.tops(context.scene))
        header_status(self.layout, f"{n} carried" if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        q, top = scene.fresing.vehicle_support, SU.current(context)
        steps(layout, context, ["Select your model (a hollow machine: type its weight)", "Press Carry my model: transporter, beams, stools and chains come by themselves",
                                "Move a support with G, then press Fit again; Delete takes one away", "Make it drive in Heavy transporters"], key="fr_how_supports", used=top is not None)
        gap(layout)
        big(layout, "fresing.supports_carry", "Carry my model", "PACKAGE")
        layout.menu("FRESING_MT_supports_load", icon="MESH_CYLINDER")
        gap(layout)
        col = split_props(layout)
        col.prop(q, "tonnes", text="Weight (t)")
        col.prop(q, "style")
        col.prop(q, "how")
        col.prop(q, "top")
        col.prop(q, "colour")
        col.prop(q, "lines")
        col.prop(q, "trains")
        units_fields.prop(col, q, "higher", "Higher by")
        gap(layout)
        if top is None:
            hint(layout, context, f"The model is only lifted: Take it off puts it back where it stood. {SAID}.")
            return
        self.found(context, layout, scene, top)

    def found(self, context, layout, scene, top):
        root, item, text = SU.load_of(scene, top), SU.item_of(scene, top), SU.kept(top)
        box = layout.box()
        box.label(text=SU.name_of(root) if root is not None else "gone from the scene", icon="OBJECT_DATA" if root is not None else "ERROR")
        if root is None or item is None or T.top_of(scene, item) is None:
            wrap(box, context, "Its transporter or its load is no longer in the scene", icon="ERROR", alert=True)
            box.operator("fresing.supports_off", icon="LOOP_BACK")
            return
        lay = T.machine(item.top)[0]
        icon = support_picture.icon(scene, top)
        if icon:
            box.template_icon(icon_value=icon, scale=7.0)
        t, said = lay.per_line(text["tonnes"] + text.get("extra", 0.0))
        source = {"shapes": "from its shapes", "typed": "as typed", "own": "about"}.get(text.get("source"), "")
        box.label(text=f"{text['tonnes']:.0f} t ({source}) on {plural(len(lay.lines), 'pair')} of wheels")
        wrap(box, context, said)
        col = box.column(align=True)
        row = col.row(align=True)
        row.menu("FRESING_MT_supports_add", icon="ADD")
        row.operator("fresing.supports_remove", icon="REMOVE")
        col.operator("fresing.supports_fit", icon="FILE_REFRESH")
        col.operator_menu_enum("fresing.supports_lash", "how", icon="LINKED")
        col.operator("fresing.supports_stands", icon="TRIA_DOWN_BAR")
        box.operator("fresing.supports_off", icon="LOOP_BACK")
        for one in text.get("said", []):                              # at the bottom: it moves no row
            wrap(box, context, one, icon="ERROR", alert=True)


CLASSES = (FRESING_MT_supports_load, FRESING_MT_supports_add)
PANELS = (FRESING_PT_vehicle_supports,)
