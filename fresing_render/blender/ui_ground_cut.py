"""Side panel: 4 Motion > Look into the ground (task 0869b). Layout rules: ui.py. The engine: ground_cut.py."""

from __future__ import annotations

import bpy

from . import ground_cut as C, soil, units_fields
from .ui import _Panel, fold, gap, header_status, hint, list_rows, split_props, steps, wrap


class FRESING_UL_ground_layers(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.split(factor=0.55, align=True)
        row.prop(item, "kind", text="", emboss=False)
        sub = row.row(align=True)
        if index == len(data.layers) - 1:
            sub.label(text="all below")
        else:
            units_fields.prop(sub, item, "thick", "")
        if item.own_colour:
            sub.prop(item, "colour", text="")


class FRESING_PT_ground_cut(_Panel, bpy.types.Panel):
    bl_label = "Look into the ground"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="SNAP_FACE")

    def draw_header_preset(self, context):
        s = C.settings(context.scene)
        header_status(self.layout, "off" if not s.on else "open" if s.open > 99.5 else f"{s.open:.0f} % open")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = C.settings(scene)
        steps(layout, context, ["Click the part that digs: a chain, a share, a wheel",
                                "Tick Cut the ground open: you see it at work",
                                "Click the cable: the depth line shows how deep it lies",
                                "For a film: 6 Animation > Add step > Cut the ground"],
              key="fr_how_ground_cut", used=bool(s.on))
        gap(layout)
        row = layout.row()
        row.scale_y = 1.3
        row.prop(s, "on", icon="CHECKBOX_HLT" if s.on else "CHECKBOX_DEHLT", toggle=True)
        col = layout.column()
        col.prop(s, "open", slider=True)

        gap(layout)
        col = split_props(layout)
        col.prop(s, "slot")
        if s.slot == "TYPED":
            units_fields.prop(col, s, "slot_deep", "Depth")
            units_fields.prop(col, s, "slot_wide", "Width")
        if s.slot == "DUG":
            self._part(layout, scene, "DIGGER", "Digs", s.digger, C.digger(scene))
        col = split_props(layout)
        col.prop(s, "where")
        if s.where == "LINE":
            col.prop(s, "start")
            col.prop(s, "end")
        else:
            self._part(layout, scene, "PART", "Goes along with", s.part, C.machine(scene))

        gap(layout)
        col = split_props(layout)
        if s.where != "LINE":
            col.prop(s, "window")
        if s.window != "WHOLE" or s.where == "LINE":
            units_fields.prop(col, s, "length", "Length")
            units_fields.prop(col, s, "shift", "Ahead")
        col.prop(s, "beside")
        if s.beside == "TYPED":
            units_fields.prop(col, s, "beside_at", "Behind the middle")
        col.prop(s, "front")
        if s.front == "PIT":
            units_fields.prop(col, s, "wide", "Width")

        gap(layout)
        self._layers(context, layout, scene, s)

        gap(layout)
        col = layout.column(align=True)
        row = col.row(align=True)
        row.prop(s, "mark")
        row.prop(s, "staff")
        if s.mark:
            self._part(layout, scene, "MARK", "Down to", s.mark_part, None, "the slot's bottom")

        body = fold(layout, "fr_more_ground_cut", "More")
        if body is not None:
            col = split_props(body)
            col.prop(s, "side")
            if s.where != "LINE":
                col.prop(s, "other_way")
            col.prop(s, "deep_on")
            sub = col.row(align=True)
            sub.enabled = s.deep_on
            units_fields.prop(sub, s, "deep", "Depth")
            col.prop(s, "mark_text")
            col.prop(s, "mark_at")
            col.prop(s, "staff_at")
            col.prop(s, "mark_size")
        for text in C.said(scene):
            wrap(layout, context, text, icon="ERROR", alert=True)
        hint(layout, context, C.G.SAY + ".")

    def _part(self, layout, scene, role: str, words: str, chosen, used, none: str = "nothing yet") -> None:
        """One line: which part, take the clicked one, let go – always drawn, so nothing moves."""
        ok = soil.alive(scene, chosen)
        ob = chosen if ok else used
        row = layout.row(align=True)
        row.label(text=f"{words}: {soil.shown_name(ob) if ob is not None else none}", icon="OBJECT_DATA")
        row.operator("fresing.ground_cut_pick", text="", icon="RESTRICT_SELECT_OFF").role = role
        sub = row.row(align=True)
        sub.enabled = ok
        sub.operator("fresing.ground_cut_clear", text="", icon="X").role = role

    def _layers(self, context, layout, scene, s) -> None:
        if not len(s.layers):
            row = layout.row(align=True)
            row.label(text="Layers: " + ", ".join(C.G.BY_ID[k].name.lower() for k, _t in C.first_layers(scene)), icon="RENDERLAYERS")
            layout.operator("fresing.ground_cut_layer", text="Change the layers", icon="GREASEPENCIL").do = "USUAL"
        else:
            row = layout.row()
            row.template_list("FRESING_UL_ground_layers", "", s, "layers", s, "layers_index", rows=list_rows(len(s.layers), 3, 5))
            side = row.column(align=True)
            for do, icon in (("ADD", "ADD"), ("REMOVE", "REMOVE"), ("UP", "TRIA_UP"), ("DOWN", "TRIA_DOWN")):
                side.operator("fresing.ground_cut_layer", text="", icon=icon).do = do
            if 0 <= s.layers_index < len(s.layers):
                it = s.layers[s.layers_index]
                row = layout.row(align=True)
                row.prop(it, "own_colour")
                sub = row.row(align=True)
                sub.enabled = it.own_colour
                sub.prop(it, "colour", text="")
        row = layout.row(align=True)
        row.prop(s, "water_on")
        sub = row.row(align=True)
        sub.enabled = s.water_on
        units_fields.prop(sub, s, "water", "")


PANELS = (FRESING_PT_ground_cut,)
CLASSES = (FRESING_UL_ground_layers,)
