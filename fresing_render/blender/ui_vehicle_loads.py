"""4 Motion > On a trailer (task 0884k). The buttons: ops_vehicle_loads.py; the work: vehicle_loads.py."""

from __future__ import annotations

import bpy

from ..core import units_text as ut
from . import ui, vehicle_loads as VL
from .ui import BIG, _has_model, _Panel, big, gap, header_status, hint, steps, wrap


def size_words(size) -> str:
    return " × ".join(ut.m(v, 2) for v in size)


class FRESING_PT_vehicle_loads(_Panel, bpy.types.Panel):
    bl_label = "On a trailer"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_model(context)

    def draw_header(self, context):
        self.layout.label(icon="PACKAGE")

    def draw_header_preset(self, context):
        its = VL.loaded(context.scene)
        lost = sum(1 for r in its if VL.on(r) is None)
        header_status(self.layout, f"{lost} of {len(its)}" if lost else str(len(its)) if its else "none", alert=bool(lost), limit=11)

    def draw(self, context):
        layout, scene = self.layout, context.scene
        load, root, its = scene.fresing.vehicle_load, VL.target(context), VL.loaded(scene)
        steps(layout, context, ["Click a part of the model you want to have on a trailer",
                                "Press 'Which trailer?': three that can carry it, with the size of the whole transport",
                                "Press 'Put it on this one': it stands on the bed, tied down, and moves with the trailer"],
              key="fr_how_vehicle_loads", used=bool(its))
        gap(layout)
        if root is None:
            wrap(layout, context, "Click a part of the model first", icon="INFO")
            return
        if VL.TEXT in root:
            self.standing(layout, context, root)
            return
        layout.label(text=VL.name_of(root), icon="OUTLINER_OB_GROUP_INSTANCE", translate=False)
        col = layout.column()
        col.use_property_split = True
        col.use_property_decorate = False
        col.prop(load, "tonnes", text="Weight (t)")
        col.prop(load, "how")
        col.prop(load, "truck")
        hint(layout, context, "Weight 0: worked out from its shapes and materials.")
        big(layout, "fresing.load_which", "Which trailer?", "VIEWZOOM", BIG).model = root.name
        got = VL.offers(scene, root)
        if got is not None:
            self.offers(layout, context, root, *got)
        if VL.trailer_picked(context) is not None:
            big(layout, "fresing.load_put_picked", "Put it on the trailer I picked", "IMPORT").model = root.name

    def offers(self, layout, context, root, size, tonnes, rows, why):
        hint(layout, context, f"It is {size_words(size)}, about {tonnes:.1f} t.")
        if not rows:
            wrap(layout, context, why + ".", icon="ERROR", alert=True)
        for k, o in enumerate(rows):
            box = layout.box()
            wrap(box, context, f"{k + 1}  {o.title}")
            col = box.column(align=True)
            for t in o.why:
                hint(col, context, t + ".", inset=12)
            wrap(box, context, f"Whole transport: {size_words(o.size)}, {o.gross:.0f} t", inset=12)
            if o.over:
                wrap(box, context, "Needs a permit: " + "; ".join(o.over), icon="ERROR", inset=12)
            else:
                wrap(box, context, "Within the usual legal size and weight", icon="CHECKMARK", inset=12)
            op = big(box, "fresing.load_put", "Put it on this one", "IMPORT")
            op.model, op.index = root.name, k
        hint(layout, context, VL.core.NOTE + " Rules differ from country to country.")

    def standing(self, layout, context, root):
        t = VL.on(root)
        layout.label(text=VL.name_of(root), icon="OUTLINER_OB_GROUP_INSTANCE", translate=False)
        if t is None:
            wrap(layout, context, "Its trailer is no longer in the project.", icon="ERROR", alert=True)
        else:
            hint(layout, context, f"Stands on: {VL.title(t)}. Move the trailer and it goes along.")
            row = layout.row(align=True)
            row.label(text="Tied down with")
            how = VL.kept(root).get("how", "auto")
            row.operator_menu_enum("fresing.load_tie", "how", text=dict(VL.HOWS).get(how, "By itself"))
            layout.operator("fresing.load_turn", icon="ARROW_LEFTRIGHT").model = root.name
        big(layout, "fresing.load_off", "Take it off the trailer", "EXPORT").model = root.name
        hint(layout, context, VL.core.NOTE)


CLASSES = (FRESING_PT_vehicle_loads,)
