"""The rows of 4 Motion > Joints that say how a joint follows another (task 0857b), drawn by ``ui_motion._draw_coupling``:
by a ratio or by a curve (its points, a ready shape), a second joint, the stop at its limits. The panel stays still: what
is wrong with the points stands on a line that is always there."""

from __future__ import annotations

import bpy

from ..core import follow_curve as FC
from . import joints
from .ops_follow import UNIT, order
from .ui import gap, hint, list_rows, split_props, wrap

_IN = {"ROTATE": "°", "SLIDE": "mm"}


class FRESING_UL_curve(bpy.types.UIList):
    """The points of the curve a joint follows by, in the order of the joint it follows"""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        n = row.row()
        n.ui_units_x = 1.2
        n.label(text=str(order(data).index(index) + 1))              # (a click here picks the row)
        row.prop(item, "x", text="")
        row.prop(item, "y", text="")

    def draw_filter(self, context, layout):
        pass

    def filter_items(self, context, data, propname):
        place = [0] * len(data.curve)
        for k, i in enumerate(order(data)):
            place[i] = k
        return [], place


def draw(context, box, s, j, lead, ratio_hint: str) -> None:
    """``j`` follows ``lead`` (by no table): everything from "By a ratio" down to the stop."""
    scene = context.scene
    curve = len(j.curve) > 0
    row = box.row(align=True)
    row.operator("fresing.joint_by", text="By a ratio", depress=not curve).mode = "RATIO"
    row.operator("fresing.joint_by", text="By a curve", depress=curve).mode = "CURVE"
    if curve:
        _points(context, box, j, lead)
    col = split_props(box)
    if not curve:
        # the unit is the label: "mm per turn" (of the joint picked right above)
        col.prop(j, "couple_ratio", text=joints.ratio_unit(lead.kind, j.kind))
    col.prop(j, "couple_offset_angle" if j.kind == "ROTATE" else "couple_offset_dist", text="Offset")
    if ratio_hint and not curve:
        wrap(box, context, ratio_hint, icon="INFO", inset=12)
    gap(box, size=0.5)
    col = split_props(box)
    col.prop_search(j, "follows2", s, "joints", text="Also follows", icon="LINKED")
    two = scene.fresing.joints.get(j.follows2) if j.follows2 else None
    if two is not None:
        col.prop(j, "ratio2", text=joints.ratio_unit(two.kind, j.kind))
    elif j.follows2:
        wrap(box, context, f"'{j.follows2}' is not there any more: pick another joint, or clear the row", icon="ERROR",
             alert=True, inset=12)
    if not joints.is_motor(j):
        row = box.row()
        row.enabled = bool(j.use_limits)
        row.prop(j, "hold_at_limits", text="Stops at its limits" if j.use_limits else
                 "Stops at its limits (Limits is off)")
    why = joints.cannot(scene, j)
    if why:
        wrap(box, context, why, icon="ERROR", alert=True, inset=12)


def _points(context, box, j, lead) -> None:
    row = box.row()
    row.operator("fresing.curve_shape", text="Ready shape…", icon="FCURVE")
    head = box.row()
    names = head.row(align=True)
    n = names.row()
    n.ui_units_x = 1.6
    n.label(text="")
    names.label(text=f"{lead.name} ({_IN[lead.kind]})")
    names.label(text=f"{j.name} ({_IN[j.kind]})")
    head.label(text="", icon="BLANK1")
    row = box.row()
    row.template_list("FRESING_UL_curve", "", j, "curve", j, "curve_index", rows=list_rows(len(j.curve), 3, 8))
    col = row.column(align=True)
    col.operator("fresing.curve_point", text="", icon="ADD").action = "ADD"
    col.operator("fresing.curve_point", text="", icon="REMOVE").action = "REMOVE"
    turns = lead.kind == "ROTATE"
    box.prop(j, "curve_repeat", text="Repeats each turn" if turns else "Starts again after the last point")
    turn = joints.round_of(j, lead)
    wrong = FC.problems(joints.curve_points(j), bool(j.curve_repeat) and turn > FC.CLOSE, turn or 360.0, UNIT[lead.kind])
    if wrong:                                   # (the same line, so nothing under it moves)
        wrap(box, context, wrong, icon="ERROR", alert=True, inset=12)
    else:
        hint(box, context, "Smooth from point to point, again and again" if j.curve_repeat else
             "Smooth from point to point; it waits beyond the ends", inset=12)


CLASSES = (FRESING_UL_curve,)
