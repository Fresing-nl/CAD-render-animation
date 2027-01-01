"""Side panel: 5 Scene & Render > Sprays water (task 0898c). Same layout rules as ui.py."""

from __future__ import annotations

import bpy

from ..core import jets as J
from ..core.words import plural
from . import jets
from . import units_fields as UF
from .ui import _Panel, big, gap, header_status, hint, list_rows, split_props, steps, wrap


class FRESING_UL_jets(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon="MOD_FLUIDSIM" if jets.alive(item) else "ERROR")
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        sub.prop(item, "on", text="", icon="PLAY" if item.on else "PAUSE", emboss=False)


class FRESING_PT_jets(_Panel, bpy.types.Panel):
    bl_label = "Sprays water"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_FLUIDSIM")

    def draw_header_preset(self, context):
        n = len(jets.items(context.scene))
        header_status(self.layout, plural(n, "nozzle") if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        s = jets.settings(scene)
        n = len(s.items)
        steps(layout, context, ["Click the part the water comes out of and press Sprays water",
                                "Pick the kind of jet",
                                "Drag the dot in the view: there the water lands",
                                "6 Animation > Add step > Spray water turns it on, off or swings it"],
              key="fr_how_jets", used=bool(n))
        gap(layout)
        big(layout, "fresing.jet_add", "Sprays water", "MOD_FLUIDSIM")
        if not n:
            hint(layout, context, "Or right-click the part in the view > Sprays water.")
            return
        row = layout.row()
        row.template_list("FRESING_UL_jets", "", s, "items", s, "index", rows=list_rows(n, 2, 6))
        col = row.column(align=True)
        col.operator("fresing.jet_remove", text="", icon="X")
        col.operator("fresing.jet_select", text="", icon="RESTRICT_SELECT_OFF")
        it = jets.active(scene)
        if it is not None:
            self._nozzle(layout, context, scene, it)
        gap(layout)
        layout.prop(s, "wet")
        self._state(layout, context, scene, it)

    def _nozzle(self, layout, context, scene, it):
        if not jets.alive(it):
            wrap(layout, context, "Its part is no longer in the project: remove it from the list.", icon="ERROR", alert=True)
            return
        k = J.KINDS[it.kind]
        layout.prop(it, "kind", text="")
        gap(layout)
        col = split_props(layout)
        col.prop(it, "flow", text="Water (l/min)")
        col.prop(it, "bar", text="Pressure (bar)")
        col.prop(it, "spread", text="Angle (°)")
        if k.shape == J.BAR:
            UF.prop(col, it, "width", text="Width")
        gap(layout)
        col = split_props(layout)
        col.prop(it, "turn", text="Left / right (°)")
        col.prop(it, "rise", text="Up / down (°)")
        if k.shape in (J.BAR, J.FAN):
            col.prop(it, "roll", text="Turned (°)")
        col.prop(it, "seed", text="Pattern")

    def _state(self, layout, context, scene, it):
        """What it does now: always at the bottom."""
        if jets.stale(scene):
            wrap(layout, context, "Something changed since the last Build: press Build & play again.", icon="FILE_REFRESH")
        elif it is not None and jets.alive(it):
            hint(layout, context, jets.words(scene, it) + ".")


CLASSES = (FRESING_UL_jets, FRESING_PT_jets)
