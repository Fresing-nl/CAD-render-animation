"""The fold "Trailer" in 4 Motion > Drive along a path (task 0884c). Drawn by ``ui_drive.py``; the work: vehicle_combos.py."""

from __future__ import annotations

import bpy

from ..core import vehicle_combos as C
from . import combo_room as CR
from . import drive as DR
from . import vehicle_combos as VC
from .ui import fold, gap, hint, split_props, wrap


class FRESING_MT_combo_hang(bpy.types.Menu):
    bl_label = "Where it hangs"

    def draw(self, context):
        self.layout.operator_context = "INVOKE_DEFAULT"
        for kind, text in (("KING_PIN", "King pin of a trailer…"), ("PLATE", "Fifth wheel of a truck…"), ("EYE", "Eye of a drawbar…"), ("HOOK", "Hook of a truck…"),
                           ("CUP", "Ball coupling of a trailer…"), ("BALL", "Tow ball of a car…")):
            self.layout.operator("fresing.combo_hang", text=text).kind = kind


def draw(layout, context) -> None:
    scene = context.scene
    n = sum(1 for c in VC.living(scene) if c.on)
    body = fold(layout, "combo", "Trailer", icon="LINKED", state=f"{n} coupled" if n else "")
    if body is None:
        return
    col = body.column(align=True)
    col.operator("fresing.combo_couple", text="Couple a trailer…", icon="LINKED")
    col.operator("fresing.combo_fetch", text="Fetch a trailer…", icon="LOOP_BACK")
    c = VC.active(scene)
    item = DR.active(scene)
    if c is None:
        hint(body, context, "Select the truck, press Couple a trailer… and click the trailer. It comes along on every path of the truck.")
    else:
        gap(body)
        _pair(body, context, scene, c, item)
    if item is not None and DR.thing_of(scene, item) is not None:
        gap(body)
        _path(body, context, scene, item)
    body.menu("FRESING_MT_combo_hang", icon="PIVOT_CURSOR")


def _pair(body, context, scene, c, item) -> None:
    row = body.row(align=True)
    row.label(text=DR.shown_name(c.trailer), icon="LINKED" if c.on else "UNLINKED")
    sub = row.row(align=True)
    sub.enabled = c.on
    sub.operator("fresing.combo_uncouple", text="Uncouple").pair = c.name
    try:
        q = VC.trailer_of(scene, c)
    except ValueError as exc:
        wrap(body, context, str(exc), icon="ERROR", alert=True)
        return
    col = split_props(body)
    col.enabled = q.steering is not None or c.steers == C.STIFF
    col.prop(c, "steers")
    if q.steering is None or not q.steering.handed or item is None:
        return
    _item, rows, i = VC.picked(c)
    row = body.row(align=True)
    row.operator("fresing.combo_point", text="Steer it by hand here", icon="ADD").pair = c.name
    sub = row.row(align=True)
    sub.enabled = len(rows) > 0
    for do, icon in (("LAST", "TRIA_LEFT"), ("NEXT", "TRIA_RIGHT"), ("REMOVE", "X")):
        op = sub.operator("fresing.combo_point", text="", icon=icon)
        op.pair, op.do = c.name, do
    col = split_props(body)
    col.enabled = i >= 0
    col.prop(c, "hand_time", text=f"Point {i + 1} of {len(rows)} at (s)" if rows else "No point yet, at (s)")
    col.prop(c, "hand_angle", text="Rear axle (°)")
    if q.steering.crab:
        col.prop(c, "hand_crab", text="All to one side (°)")


def _path(body, context, scene, item) -> None:
    """What the picked path does with a trailer, backing in, and the room it needs."""
    end = next(((what, name) for t, what, name in VC.events(item) if t == "END"), ("", ""))
    split = body.split(factor=0.4)
    name = split.row()
    name.alignment = "RIGHT"
    name.label(text="At its end")
    row = split.row(align=True)
    for what, text in (("NONE", "Nothing"), ("PUT", "Put down"), ("PICK", "Couple")):
        row.operator("fresing.combo_at_end", text=text, depress=(end[0] or "NONE") == what).what = what
    body.operator_context = "INVOKE_DEFAULT"
    body.operator("fresing.combo_back_in", text="Back it in…", icon="IMPORT")
    ob = CR.of(scene, item)
    row = body.row(align=True)
    row.operator("fresing.combo_room", text="Show the room it needs", icon="MOD_LENGTH")
    sub = row.row(align=True)
    sub.enabled = ob is not None
    sub.operator("fresing.combo_room", text="", icon="X").off = True
    if ob is not None:
        if CR.old(scene, item):
            wrap(body, context, "The path was changed since: press Show the room it needs again", icon="ERROR")
        for k, t in enumerate(CR.said(ob)[:4]):
            red = t.startswith("Red:")
            wrap(body, context, t, icon="ERROR" if red else "INFO" if k == 0 else "NONE", alert=red)
        hint(body, context, CR.NO + ".")


CLASSES = (FRESING_MT_combo_hang,)
