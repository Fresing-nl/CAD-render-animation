"""Side panel: 5 Scene & Render > Moving water (task 0862b). Layout rules: ui.py. Every row is always there, so nothing moves
when a part is picked or the water is being worked out; what is left out stands at the bottom."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import moving_water as MW
from . import ops_moving_water as O
from .ui import _Panel, fold, gap, header_status, split_props, steps, wrap


class FRESING_PT_moving_water(_Panel, bpy.types.Panel):
    bl_label = "Moving water"
    bl_parent_id = "FRESING_PT_scene"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon="MOD_FLUIDSIM")

    def draw_header_preset(self, context):
        n = MW.count(context.scene)
        rt = MW._RT.get(context.scene.name)
        bad = rt is not None and bool(rt.failed)
        header_status(self.layout, plural(n, "part") if n else "none", icon="ERROR" if bad else "NONE", alert=bad)

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing.moving_water
        many = MW.count(scene)
        steps(layout, context, ["Outdoor tab: a river, a pond or a lake", "Put a part in it and select it",
                                "Tick Moves the water", "Move it, or Build & play"],
              key="fr_how_moving_water", used=many > 0)
        gap(layout)
        ob = O.active(context)
        layout.label(text=MW.Out.title(scene, ob) if ob is not None else "No part selected",
                     icon="OBJECT_DATA" if ob is not None else "RESTRICT_SELECT_ON")
        on = ob is not None and MW.ticked(scene, ob) is not None
        row = layout.row()
        row.operator("fresing.moving_water_tick", text="Moves the water", depress=on,
                     icon="CHECKBOX_HLT" if on else "CHECKBOX_DEHLT")
        text, icon, plain = MW.words_for(scene, ob)
        row = layout.row()
        row.active = not plain
        row.alert = icon == "ERROR"
        row.label(text=text, icon=icon)

        gap(layout)
        row = layout.row(align=True)
        row.label(text=f"{plural(many, 'part')} in all" if many else "No part moves the water",
                  icon="MOD_FLUIDSIM")
        row.operator("fresing.moving_water_select", text="", icon="RESTRICT_SELECT_OFF")
        body = fold(layout, "moving_water_more", "More", closed=True)
        if body is not None:
            col = split_props(body)
            it = MW.entry(scene, ob)
            if it is not None:
                col.prop(it, "body")
            else:                                        # (the row is always there: nothing moves)
                sub = col.row()
                sub.active = False
                sub.label(text="Counts as: nothing ticked")
            col.prop(s, "cells")
            col.prop(s, "down")
            col.prop(s, "foam", slider=True)
            col.prop(s, "traces")
            col.prop(s, "seen")

        gap(layout)
        text, icon = MW.state_words(scene)
        got, n = MW.frames(scene)
        row = layout.row(align=True)
        sub = row.row(align=True)
        sub.active = bool(n)
        rt = MW._RT.get(scene.name)
        sub.alert = icon == "ERROR"
        sub.progress(factor=got / n if n else 0.0, type="BAR", text=text)
        again = rt is not None and (rt.stale or bool(rt.failed))
        row.operator("fresing.moving_water_work", text="",
                     icon="FILE_REFRESH" if again else "PLAY" if rt is not None and rt.paused else "PAUSE")
        for t in MW.notes(scene)[:4]:
            wrap(layout, context, t, icon="INFO")


CLASSES = (FRESING_PT_moving_water,)
