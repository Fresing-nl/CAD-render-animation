"""Side panel: 4 Motion > Live ground (task 0861b). Layout rules: ui.py. The engine: soil.py."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import soil, soil_look, units_fields
from .ops_soil import FRESING_OT_soil_group, chain_of, picked
from .ui import _Panel, gap, header_status, hint, list_rows, split_props, steps, wrap


class FRESING_UL_soil_parts(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        gone = not soil.alive(context.scene, item.part)
        row = layout.split(factor=0.62, align=True)
        row.label(text=item.name if gone else soil.shown_name(item.part), icon="ERROR" if gone else "OBJECT_DATA")
        what = "digs a slot" if item.slot else "takes away" if item.takes_on else "presses" if item.press else "cuts"
        row.label(text="gone" if gone else what)


class FRESING_PT_soil(_Panel, bpy.types.Panel):
    bl_label = "Live ground"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="RNDCURVE")

    def draw_header_preset(self, context):
        s = soil.settings(context.scene)
        n = len(s.parts)
        run = soil.run_of(context.scene, new=False)
        if n and run is not None and run.film is not None and run.done < run.pictures():
            header_status(self.layout, f"{run.done} of {run.pictures()}")
        else:
            header_status(self.layout, (plural(n, "part") if s.show else "off") if n else "none")

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = soil.settings(scene)
        steps(layout, context, ["Click a part that digs: a share, a bucket, a wheel",
                                "Tick Moves the ground: the sand is made by itself",
                                "Drag the part or its joint's slider: it digs",
                                "Build & play: the ground is worked out for the film"],
              key="fr_how_soil", used=len(s.parts) > 0)
        gap(layout)
        self._tick(context, layout, scene, s)
        if not len(s.parts):
            hint(layout, context, "The part then cuts, pushes and heaps up the soil wherever it goes. " + soil.SAY + ".")
            return
        row = layout.row()
        row.template_list("FRESING_UL_soil_parts", "", s, "parts", s, "parts_index", rows=list_rows(len(s.parts), 1, 5))
        row.column(align=True).operator("fresing.soil_remove", text="", icon="REMOVE")
        if 0 <= s.parts_index < len(s.parts):
            it = s.parts[s.parts_index]
            col = split_props(layout)
            sub = col.column()
            sub.enabled = not it.slot                    # (a slot is dug: neither pressed nor scooped)
            sub.prop(it, "press")
            sub.prop(it, "takes_on")
            sub = sub.row(align=True)
            sub.enabled = it.takes_on
            sub.prop(it, "takes")
            self._slot(context, layout, it)

        gap(layout)
        col = split_props(layout)
        col.prop(s, "kind")
        col.prop(s, "place")
        row = col.row(align=True)
        bed = soil.ground_kind(scene) == "BED"
        row.enabled = bed
        units_fields.prop(row, s, "level", "Height")
        row.operator("fresing.soil_level", text="", icon="IMPORT")
        col.prop(s, "hard_on")
        sub = col.row(align=True)
        sub.enabled = s.hard_on
        units_fields.prop(sub, s, "hard", "Depth")
        col.prop(s, "falls")
        sub = col.row(align=True)
        sub.enabled = s.falls > 0.0
        sub.prop(s, "falls_time")
        col.prop(s, "detail")
        self._look(context, layout, scene, s)

        gap(layout)
        row = layout.row(align=True)
        row.prop(s, "show", toggle=True, text="Show the ground", icon="HIDE_OFF" if s.show else "HIDE_ON")
        run = soil.run_of(scene, new=False)
        sub = row.row(align=True)
        sub.enabled = run is not None and run.sim is not None and run.film is None
        sub.operator("fresing.soil_smooth", icon="BRUSH_DATA")
        self._state(context, layout, s, run)

    def _tick(self, context, layout, scene, s) -> None:
        """The tick for what is selected – always drawn, so nothing moves when a part is clicked."""
        obs = picked(context)
        on = bool(obs) and all(soil.row_of(scene, ob) is not None for ob in obs)
        col = layout.column(align=True)
        row = col.row(align=True)
        row.label(text=soil.shown_name(obs[0]) if len(obs) == 1 else plural(len(obs), "part") if obs else "No part clicked",
                  icon="RESTRICT_SELECT_OFF")
        row = col.row(align=True)
        row.scale_y = 1.3
        row.operator("fresing.soil_tick", icon="CHECKBOX_HLT" if on else "CHECKBOX_DEHLT", depress=on)
        up = FRESING_OT_soil_group.above(context.object) if len(obs) == 1 and context.object in obs else None
        row = col.row(align=True)
        row.enabled = up is not None and soil.row_of(scene, up) is None
        row.operator("fresing.soil_group", text=f"All of {soil.shown_name(up)}" if up is not None else "Its whole sub-assembly")
        item = chain_of(scene, context.object) if len(obs) == 1 else None
        row = col.row(align=True)
        row.enabled = item is not None and soil.row_of(scene, item.run) is None
        row.operator("fresing.soil_chain", text=f"The chain on it: {soil.shown_name(item.run)}" if item is not None else "The chain on it")

    def _slot(self, context, layout, it) -> None:
        """A deep, narrow slot (task 0920): its tick and, always as high, what belongs to it."""
        box = layout.box()
        box.prop(it, "slot", icon="CHECKBOX_HLT" if it.slot else "CHECKBOX_DEHLT")
        col = split_props(box)
        col.enabled = it.slot
        units_fields.prop(col, it, "slot_width", "Width (0: the part's own)")
        units_fields.prop(col, it, "slot_hold", "Stays open behind it for")
        units_fields.prop(col, it, "slot_within", "Falls shut within")
        col.prop(it, "slot_own")
        sub = col.row(align=True)
        sub.enabled = not it.slot_own
        sub.prop(it, "slot_shuts")
        col.prop(it, "slot_up")
        col.prop(it, "slot_heaps")

    def _look(self, context, layout, scene, s) -> None:
        """How it looks (task 0861c): crumbs, wet below the water, dust and the cloud under water."""
        gap(layout)
        box = layout.box()
        box.label(text="How it looks", icon="SHADING_TEXTURE")
        col = split_props(box)
        col.prop(s, "crumbs")
        col.prop(s, "water_on")
        sub = col.row(align=True)
        sub.enabled = s.water_on
        units_fields.prop(sub, s, "water", "Its height")
        col.prop(s, "dust", slider=True)
        units_fields.prop(col, s, "sight", "Cloud sight")
        ground, sea = soil_look.water_of(scene)
        hint(box, context, "Dust and cloud show in the film" + (": a cloud under water, dust above it" if sea is not None else
                                                              ". The cloud needs a sea") + ". They make a render slower")

    def _state(self, context, layout, s, run) -> None:
        """What it is doing – at the bottom, so nothing above it moves."""
        if not s.show:
            hint(layout, context, "Off: the ground is as it was. Your choices stay")
            return
        if run is None:
            hint(layout, context, "Works itself out in a moment")
            return
        if run.film is not None and run.pictures():
            n, k = run.pictures(), run.done
            layout.progress(factor=k / n, text=f"Ground: picture {k} of {n}" if k < n else f"Ground worked out: {plural(n, 'picture')}")
            if k >= n:
                hint(layout, context, f"A render of this film first works the ground out again: about {seconds(run.worked)}")
        for text in (*run.said, *run.refused, *run.fault):
            wrap(layout, context, text, icon="ERROR", alert=True)
        if run.deep:
            wrap(layout, context, f"{run.deep}: {soil.DEEP_SAYS}", icon="INFO")
        far = run.far()
        if far:
            wrap(layout, context, far, icon="INFO")
        elif run.film is None:
            hint(layout, context, "Dug by hand: it stays until you close the project, and is not in a render from the queue. For a film: Build & play")
        hint(layout, context, soil.SAY + ".")


def seconds(s: float) -> str:
    return f"{max(s, 1.0):.0f} s" if s < 90 else f"{s / 60:.0f} min"


PANELS = (FRESING_PT_soil,)
CLASSES = (FRESING_UL_soil_parts,)
