"""Side panel: the box of the step "Lift a cable over" in 6 Animation (task 0870d). Layout rules: ui.py."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import build, cable_lift, paths
from . import units_fields as UF
from .ui import MEDIUM, big, gap, hint, split_props, wrap


class FRESING_UL_cable_lift(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        it = paths.find(context.scene, item.name)
        row = layout.split(factor=0.55, align=True)
        text = (item.part.get(build.PROP_NAME) or item.part.name) if item.part is not None else "From the rack"
        row.label(text=f"{index + 1}. {text}", icon="ERROR" if item.problem or it is None else "CURVE_PATH")
        row.label(text="to " + (paths.label(it) if it is not None else item.name))


def draw_step(context, box, col, scene, a, b) -> None:
    item = cable_lift.get(scene, b.cable_lift)
    if item is None or not len(item.rows):
        hint(box, context, "A crane takes a cable from a rack and lays it over a quadrant. First lay the cable over it: "
             "4 Motion > Cables and paths > From / into the ground", inset=12)
        big(box, "fresing.cable_lift", "Cable, rack, hook, quadrant…", "EYEDROPPER", MEDIUM).next = False
        return
    crane = cable_lift.crane_of(scene, item)
    col.label(text=f"Crane: {crane.name if crane is not None else 'gone'}")
    col.prop(item, "gear", text="Held by")
    UF.prop(col, item, "leg", text="Length")
    gap(box, size=0.5)
    row = box.row()
    row.template_list("FRESING_UL_cable_lift", "", item, "rows", item, "rows_index", rows=max(3, min(len(item.rows), 8)))
    side = row.column(align=True)
    side.operator("fresing.cable_lift_remove", text="", icon="REMOVE")
    side.operator("fresing.cable_lift_order", text="", icon="TRIA_UP").up = True
    side.operator("fresing.cable_lift_order", text="", icon="TRIA_DOWN").up = False
    r = item.rows[min(max(item.rows_index, 0), len(item.rows) - 1)]
    sub = split_props(box)
    cable = paths.find(scene, r.name)
    if cable is not None:
        sub.prop(cable, "sea_weight", text="In water (kg/m)")
    UF.prop(sub, r, "clear", text="Goes over by")
    sub.prop(r, "fetch", text="To the cable (s)")
    sub.prop(r, "lift", text="Lift it over (s)")
    big(box, "fresing.cable_lift", "Next cable…", "ADD", MEDIUM).next = True
    row = box.row(align=True)
    row.operator("fresing.cable_lift_times", text="Propose times", icon="TIME")
    row.operator("fresing.cable_lift", text="Click again…", icon="EYEDROPPER").next = False
    why = cable_lift.problem(scene, item, b.cable_lift)
    if why:
        wrap(box, context, why[0].upper() + why[1:], icon="ERROR", alert=True, inset=12)
    else:
        hint(box, context, f"{plural(len(item.rows), 'cable')} in {cable_lift.seconds(item):.0f} s. "
             "Lifting estimates the hanging weight in air. At 0 kg/m the load is unchecked.", inset=12)
    if r.problem:
        wrap(box, context, r.problem, icon="ERROR", alert=True, inset=12)


CLASSES = (FRESING_UL_cable_lift,)
