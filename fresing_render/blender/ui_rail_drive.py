"""The fold "Trains on tracks" in 4 Motion > Drive along a path, and the Train step's box in 6 Animation (task 0905e2). Drawn by ``ui_drive.py`` and
``steps/rail_drive.py``; the work: rail_drive.py. Layout rules: ui.py."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import rail_drive as T
from . import rails
from .ui import big, fold, gap, hint, list_rows, split_props, wrap


class FRESING_UL_trains(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.prop(item, "name", text="", emboss=False, icon="TRACKING" if len(item.cars) else "ERROR")


def draw(layout, context) -> None:
    scene = context.scene
    s = scene.fresing
    n = len(s.trains)
    body = fold(layout, "trains", "Trains on tracks", icon="TRACKING", state=plural(n, "train") if n else "")
    if body is None:
        return
    if not rails.text(scene):
        hint(body, context, "Draw tracks first: Fresing > Surroundings maker… > Outdoor > Railway tracks. Then put a train on them here.")
        return
    col = split_props(body)
    col.prop(s, "train_kind")
    row = col.row()
    row.enabled = s.train_kind in T.WAGONS
    row.prop(s, "train_wagons")
    body.operator("fresing.train_put", text="Put it on the track…", icon="IMPORT")
    big(body, "fresing.train_send", "Send it along the track…", "TRACKING")
    if not n:
        hint(body, context, "Send it: click the train, then where it goes, then Enter. Your own crane or machine on rails goes the same way: click it as the train.")
        return
    row = body.row()
    row.template_list("FRESING_UL_trains", "", s, "trains", s, "trains_index", rows=list_rows(n, 1, 5))
    row.column(align=True).operator("fresing.train_remove", text="", icon="REMOVE")
    item = T.active(scene)
    if item is None:
        return
    try:
        words, bad = T.summary(scene, item), False
        notes = T.ride_of(scene, item).notes
    except ValueError as exc:
        words, bad, notes = str(exc), True, ()
    wrap(body, context, words, icon="ERROR" if bad else "TIME", alert=bad)
    body.operator("fresing.train_live", text="Drive it yourself…", icon="EVENT_UP_ARROW")
    row = body.row(align=True)
    row.enabled = bool(item.hand)
    row.prop(item, "plays", expand=True)
    unit = T._unit()[1]
    gap(body)
    col = split_props(body)
    col.enabled = item.plays == "TRIP"
    col.prop(item, "speed", text=f"Speed ({unit})")
    col.prop(item, "wait", text="Waits first (s)")
    col.prop(item, "sway")
    _stop(body, item, unit)
    gap(body)
    body.operator("fresing.train_turn", icon="FILE_REFRESH")
    body.operator("fresing.train_add_step", icon="RENDER_ANIMATION")
    from . import rail_work
    rail_work.panel(body, context)
    line = T.SAID[0] or (notes[0] if notes else "")
    if line:
        wrap(body, context, line, icon="INFO")


def _stop(body, item, unit) -> None:
    """The picked stop (always drawn, so nothing moves when one is clicked)."""
    g = T.picked_goal(item) if item.plays == "TRIP" else None
    row = body.row(align=True)
    row.label(text=f"Stop {item.goal + 1}" if g is not None else "No stop picked: click one in the view", icon="DOT")
    sub = row.row(align=True)
    sub.enabled = g is not None
    op = sub.operator("fresing.train_here", text="", icon="X")
    op.what, op.picked = "DELETE", True
    col = split_props(body)
    col.enabled = g is not None
    col.prop(item, "goal_speed", text=f"To here ({unit})")
    col.prop(item, "goal_wait", text="Stands here (s)")
    col.prop(item, "goal_stops")


def draw_step(context, box, col, scene, a, b) -> None:
    """The Train step's box."""
    col.prop_search(b, "train", scene.fresing, "trains", text="Train", icon="TRACKING")
    item = T.get(scene, b.train)
    if item is None:
        hint(box, context, "Pick a train. Put one on a track in 4 Motion > Drive along a path > Trains on tracks.", inset=12)
        return
    try:
        wrap(box, context, T.summary(scene, item), icon="TIME", inset=12)
    except ValueError as exc:
        wrap(box, context, str(exc), icon="ERROR", alert=True, inset=12)
    box.prop(b, "drive_blur")


CLASSES = (FRESING_UL_trains,)
