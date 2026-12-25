"""Side panel: 4 Motion > Carries material (task 0898b). Layout rules: ui.py. The work: carried.py, ops_carried.py."""

from __future__ import annotations

import bpy

from ..core import places
from ..core.words import plural
from . import carried, ops_carried, soil, units_fields
from .ops_soil import FRESING_OT_soil_group, picked
from .ui import _Panel, gap, header_status, hint, list_rows, split_props, steps, wrap
from .ui_soil import seconds


class FRESING_UL_carried_parts(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        gone = not soil.alive(context.scene, item.part)
        row = layout.split(factor=0.5, align=True)
        row.label(text=item.name if gone else soil.shown_name(item.part), icon="ERROR" if gone else "OBJECT_DATA")
        row.label(text="gone" if gone else f"{carried.NAME_OF[item.kind]}, {item.full:.0f} %")


class FRESING_PT_carried(_Panel, bpy.types.Panel):
    bl_label = "Carries material"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_FLUIDSIM")

    def draw_header_preset(self, context):
        s = carried.settings(context.scene)
        n = len(s.parts)
        run = soil.run_of(context.scene, new=False)
        if n and run is not None and run.film is not None and run.done < run.pictures():
            header_status(self.layout, f"{run.done} of {run.pictures()}")
        else:
            header_status(self.layout, (plural(n, "part") if s.show else "off") if n else "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = carried.settings(scene)
        steps(layout, context, ["Click a bed, a bucket or a drum",
                                "Carries material: its inside is shown. Use it takes it",
                                "Pick the material and how full it is",
                                "Drag its joint: it runs out when the part tips or a flap opens",
                                f"Fill and Empty are steps in {places.where('animation')}"],
              key="fr_how_carried", used=len(s.parts) > 0)
        gap(layout)
        self._pick(context, layout, scene)
        if not len(s.parts):
            return
        row = layout.row()
        row.template_list("FRESING_UL_carried_parts", "", s, "parts", s, "parts_index", rows=list_rows(len(s.parts), 1, 6))
        row.column(align=True).operator("fresing.carry_remove", text="", icon="REMOVE")
        run = soil.run_of(scene, new=False)
        if 0 <= s.parts_index < len(s.parts):
            self._part(context, layout, scene, s.parts[s.parts_index], run)

        gap(layout)
        col = split_props(layout)
        row = col.row(align=True)
        row.enabled = not soil.ticked(scene)
        units_fields.prop(row, s, "level", "Floor's height")
        row.operator("fresing.carry_level", text="", icon="IMPORT")
        row = layout.row(align=True)
        row.prop(s, "show", toggle=True, text="Show the material", icon="HIDE_OFF" if s.show else "HIDE_ON")
        sub = row.row(align=True)
        sub.enabled = s.show and run is not None and run.sim is not None and run.film is None
        sub.operator("fresing.carry_again", icon="FILE_REFRESH")
        self._state(context, layout, s, run)

    def _pick(self, context, layout, scene) -> None:
        """What is clicked – always drawn; what was found for it takes its place until it is taken or left."""
        got = ops_carried.trying(scene)
        if got is not None:
            box = layout.box()
            col = box.column(align=True)
            c = got.choices
            col.label(text=soil.shown_name(c.part), icon="RESTRICT_SELECT_OFF")
            row = col.row(align=True)
            row.label(text="It is a")
            row.operator_menu_enum("fresing.carry_kind", "what", text=carried.CM.KINDS[c.what][0])
            if got.said:
                wrap(col, context, got.said, icon="ERROR", alert=True, inset=12)
            else:
                water = "" if c.what in ("DRUM", "TANK") else f", {carried.m3(got.heaped)} heaped up"
                wrap(col, context, f"Room for {carried.m3(got.level)} up to its edge{water}. The view shows it in green", icon="INFO", inset=12)
            if c.what not in ("DRUM", "BUCKET", "GRAB"):
                self._flap(col, c)
            row = box.row(align=True)
            row.scale_y = 1.3
            row.operator("fresing.carry_take", icon="CHECKMARK")
            row.operator("fresing.carry_cancel", icon="X")
            return
        obs = picked(context)
        on = len(obs) == 1 and carried.row_of(scene, obs[0]) is not None
        col = layout.column(align=True)
        col.label(text=soil.shown_name(obs[0]) if len(obs) == 1 else plural(len(obs), "part") if obs else "No part clicked",
                  icon="RESTRICT_SELECT_OFF")
        row = col.row(align=True)
        row.scale_y = 1.3
        row.operator("fresing.carry_part", icon="CHECKBOX_HLT" if on else "CHECKBOX_DEHLT", depress=on)
        up = FRESING_OT_soil_group.above(context.object) if len(obs) == 1 and context.object in obs else None
        row = col.row(align=True)
        row.enabled = up is not None and carried.row_of(scene, up) is None
        row.operator("fresing.carry_group", text=f"All of {soil.shown_name(up)}" if up is not None else "Its whole sub-assembly")

    @staticmethod
    def _flap(col, it) -> None:
        row = col.row(align=True)
        row.label(text=f"Shut by {soil.shown_name(it.gate)}" if it.gate is not None else "No flap: click one", icon="LINKED")
        row.operator("fresing.carry_gate", text="Take off" if it.gate is not None else "It shuts it")

    def _part(self, context, layout, scene, it, run) -> None:
        col = split_props(layout)
        col.prop(it, "what")
        col.prop(it, "kind")
        col.prop(it, "full", slider=True)
        if it.what in ("BUCKET", "GRAB"):
            col.prop(it, "digs")
        elif it.what == "DRUM":
            col.prop(it, "turns")
        else:
            self._flap(col, it)
            sub = col.column()
            sub.enabled = it.gate is not None
            sub.prop(it, "opens")
        now = carried.now_in(scene).get(it.uid)
        hint(layout, context, f"Now in it: {carried.m3(now[0])} of {carried.m3(now[1])}" if now is not None else "Now in it: –")

    def _state(self, context, layout, s, run) -> None:
        """What it is doing – at the bottom, so nothing above it moves."""
        if not s.show:
            hint(layout, context, "Off: the parts are drawn empty. Your choices stay")
            return
        if run is None:
            hint(layout, context, "Works itself out in a moment")
            return
        if run.film is not None and run.pictures():
            n, k = run.pictures(), run.done
            layout.progress(factor=k / n, text=f"Material: picture {k} of {n}" if k < n else f"Material worked out: {plural(n, 'picture')}")
            if k >= n:
                hint(layout, context, f"A render of this film first works it out again: about {seconds(run.worked)}")
        for text in (*run.said, *run.fault):
            wrap(layout, context, text, icon="ERROR", alert=True)
        if run.film is None:
            hint(layout, context, "Moved by hand: it stays until you close the project, and is not in a render from the queue. For a film: Build & play")
        hint(layout, context, soil.SAY + ".")


PANELS = (FRESING_PT_carried,)
CLASSES = (FRESING_UL_carried_parts,)
