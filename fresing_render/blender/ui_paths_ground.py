"""Side panel: the fold "From / into the ground" of 4 Motion > Cables and paths (task 0870b)."""

from __future__ import annotations

import bpy

from . import ops_paths_ground, paths, paths_ground
from . import units_fields as UF
from .ui import MEDIUM, big, fold, gap, hint, split_props, wrap


class FRESING_UL_ground_order(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        cb = paths.find(context.scene, item.cable)
        row = layout.row(align=True)
        row.label(text=item.cable, icon="CURVE_PATH")
        if cb is not None:
            sub = row.row(align=True)
            sub.ui_units_x = 6.2
            sub.prop(cb, "diameter", text="")


def ground_fold(layout, context, cb) -> None:
    """``cb``: the chosen cable or None (an empty list: the fold offers the first cable)."""
    scene = context.scene
    s = scene.fresing
    on = paths_ground.is_ground(cb)
    body = fold(layout, "fr_cables_ground", "From / into the ground" + (" (on)" if on else ""), "SEQ_HISTOGRAM")
    if not body:
        return
    lay = ops_paths_ground.chosen_lay(scene)
    if lay is None:
        wrap(body, context, "Cables lie on the ground before a machine that drives; it takes them up over its wheels or quadrants and "
             "lays them into the ground behind it", icon="INFO")
    body.label(text="The first cable" if lay is None else "The next cable", icon="ADD")
    col = split_props(body)
    col.prop(s, "ground_kind", text="Kind")
    col.prop(s, "ground_thickness", text="Thickness")
    if lay is not None:
        big(body, "fresing.ground_cable", "Next cable…", "ADD", MEDIUM).next = True
    big(body, "fresing.ground_cable", "Cable from the ground…" if lay is None else "First cable of another guide…", "TRACKING",
        MEDIUM).next = False
    body.operator("fresing.ground_cable", text="Several cables…", icon="ADD").bundle = True
    if lay is None:
        return
    gap(body, size=0.5)
    row = body.row(align=True)
    row.label(text=f"Guide: {lay.name}", icon="EMPTY_SINGLE_ARROW")
    if lay.problem:
        wrap(body, context, lay.problem, icon="ERROR", alert=True)
    col = split_props(body)
    col.prop(lay, "mover", text="Moved by")
    hint(body, context, f"Now: {paths_ground.mover_words(scene, lay)}")
    col = split_props(body)
    col.prop(lay, "depth_from", text="Depth")
    sub = col.column()
    sub.enabled = lay.depth_from == "TYPED"                 # (greyed, not hidden: the panel stays still)
    UF.prop(sub, lay, "depth", text="Typed")
    UF.prop(col, lay, "ahead", text="Lies ahead")
    UF.prop(col, lay, "behind", text="Lies behind")
    UF.prop(col, lay, "pickup", text="Up before")
    col.prop(lay, "draw_from", text="Gives way")

    gap(body, size=0.5)
    body.label(text="In the guide, " + ("from the left" if lay.arrange == "BESIDE" else "from the bottom"), icon="ALIGN_JUSTIFY")
    row = body.row()
    row.template_list("FRESING_UL_ground_order", "", lay, "order", lay, "order_index", rows=5)
    side = row.column(align=True)
    side.operator("fresing.ground_order", text="", icon="TRIA_UP").way = "UP"
    side.operator("fresing.ground_order", text="", icon="TRIA_DOWN").way = "DOWN"
    col = split_props(body)
    col.prop(lay, "arrange", text="They lie")
    col.prop(lay, "gap", text="Gap")
    col.prop(lay, "width", text="Guide inside")
    body.prop(lay, "own_order", text="This order is mine")
    notes = paths_ground.notes_of(lay)
    if notes:
        gap(body, size=0.5)
        for text in notes[:6]:
            wrap(body, context, text, icon="INFO")
        if len(notes) > 6:
            hint(body, context, f"… and {len(notes) - 6} more")
    hint(body, context, "It looks right; it is no calculation of forces")


CLASSES = (FRESING_UL_ground_order,)
