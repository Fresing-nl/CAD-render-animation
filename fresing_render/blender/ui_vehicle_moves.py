"""4 Motion > What a vehicle can do (task 0888f): a slider per move, a whole stop, what stands around it. The buttons: ops_vehicle_moves.py."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import ui, vehicle_moves as VM
from .ops_vehicle_moves import current
from .ui import BIG, _Panel, big, gap, header_status, steps, where, wrap

ICON = "AUTO"


class FRESING_PT_vehicle_moves(_Panel, bpy.types.Panel):
    bl_label = "What a vehicle can do"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    def draw_header(self, context):
        self.layout.label(icon=ICON)

    def draw_header_preset(self, context):
        n = len(VM.listed(context.scene))
        header_status(self.layout, plural(n, "vehicle") if n else "none")

    def draw(self, context):
        layout, scene = self.layout, context.scene
        s, root = scene.fresing, current(context)
        made = root is not None and VM.is_made(root)
        steps(layout, context, ["Add a bus, or click a vehicle that stands in the view",
                                "Drag its sliders: doors, ramp, flaps, lift, charging arm, wipers",
                                "Press Stop here for a whole stop on the time line, or give it a path and click the point where it stops",
                                "Press Build & play"], key="fr_how_vehicle_moves", used=made)
        gap(layout)
        layout.operator_menu_enum("fresing.bus_add", "kind", text="Add a bus", icon="ADD")
        if root is None:
            if VM.listed(scene):
                wrap(layout, context, "Click a vehicle in the view", icon="INFO")
            return
        gap(layout)
        layout.label(text=root.name, icon=ICON)
        if not made:
            big(layout, "fresing.vehicle_moves_make", "Make its moves", "CON_ROTLIKE", BIG)
            return
        have = VM.leads_of(scene, root)
        index = {lm.name: i for i, lm in enumerate(s.lead_motions)}
        col = layout.column(align=True)
        for m, lm in VM.in_panel(have):
            row = col.row(align=True)
            row.prop(lm, "position", text=lm.name.partition(": ")[2] or lm.name, slider=True)
            row.operator("fresing.lead_play", text="", icon="PLAY").index = index[lm.name]
            row.operator("fresing.vehicle_move_step", text="", icon="ADD").move = m
        gap(layout)
        box = layout.column(align=True)
        row = box.row(align=True)
        row.prop(s, "vehicle_stand")
        row.prop(s, "vehicle_ramp", toggle=True)
        big(box, "fresing.vehicle_stop_here", "Stop here", "PAUSE")
        box.operator("fresing.vehicle_stop_at", icon="CURVE_PATH")
        ui.hint(layout, context, f"A stop is made of ordinary steps in {where('animation')}: move or change each one there.")
        gap(layout)
        p = VM.place_of(root)
        row = layout.column(align=True)
        row.label(text=f"Kerb {p.kerb * 100:.0f} cm · rails {p.contact:.2f} m")
        row.operator("fresing.vehicle_look_round", text="Measure kerb and mast", icon="DRIVER_DISTANCE")
        for text in VM.notes(scene, root):
            wrap(layout, context, text, icon="ERROR", alert=True)
        gap(layout)
        layout.operator("fresing.vehicle_moves_remove", icon="X")


CLASSES = (FRESING_PT_vehicle_moves,)
