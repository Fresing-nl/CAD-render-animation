"""Set up a tracked machine: the six pages of the Set-up window, and 4 Motion > Machines on track sets (task 0868a). Same
layout rules as ui.py. The buttons: ops_track_ride.py; the work: track_ride.py."""

from __future__ import annotations

import bpy

from ..core import track_sets as S
from ..core import units_text as ut
from ..core.words import plural
from . import track_ride as TR, ui, units_fields
from .ui import BIG, _has_project, _Panel, big, gap, header_status, list_rows, steps, where, wrap

ICON = "MOD_ARRAY"
KIND = "TRACKED"
SEP = ";"
FROM = {"pin": "its pin", "middle": "middle of its tracks", "clicked": "clicked"}
_KEPT: dict = {}            # what a page needs of the model, per state of the project (a page draws at every mouse move)


def _kept(scene, rig, what: str, make):
    key = (rig.uid, what)
    state = (hash(rig.data), hash(rig.made), rig.top.name if rig.top is not None else "", len(scene.fresing.joints),
             len(bpy.data.objects))
    hit = _KEPT.get(key)
    if hit is None or hit[0] != state:
        if len(_KEPT) > 60:
            _KEPT.clear()
        hit = _KEPT[key] = (state, make())
    return hit[1]


def _show(row, keys: list) -> None:
    row.operator("fresing.trackset_show", text="", icon="RESTRICT_SELECT_OFF").parts = SEP.join(keys)


def _need_machine(layout, context):
    rig = TR.active(context.scene)
    if rig is None:
        wrap(layout, context, "Click the machine's frame first: step 1", icon="INFO")
        return None
    if rig.top is None:
        wrap(layout, context, "The machine is no longer in the model: click its frame again in step 1", icon="ERROR",
             alert=True)
        return None
    return rig


# ---------------------------------------------------------------------------------------------------------------------
# the pages
# ---------------------------------------------------------------------------------------------------------------------

def _frame_done(context) -> str:
    rig = TR.active(context.scene)
    return f"{rig.name}: {S.count_words(TR.draft(rig))}" if rig is not None and rig.top is not None else ""


def _frame(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    wrap(layout, context, "Click a part of the machine's frame in the main window – something above the tracks –, then press "
                          "Use clicked. Its track sets are looked for at once.", icon="INFO")
    big(layout, "fresing.trackset_frame", "Use clicked", "RESTRICT_SELECT_OFF")
    rig = TR.active(scene)
    if rig is None:
        return
    if rig.top is None:
        _need_machine(layout, context)
        return
    done_line(layout, context, _frame_done(context))
    layout.prop(rig, "name", text="Name")
    sp = TR.draft(rig)
    if not sp["sets"]:
        wrap(layout, context, f"No tracks were found. Add them in {where('FRESING_PT_tracks')} first, so their links run; or "
                              "click the parts of each set in step 2.", icon="INFO")
    if sp.get("on"):
        ui.hint(layout, context, f"Joint '{sp['on']}' moves the frame and the sets: the machine rides on it.")


def _sets_done(context) -> str:
    rig = TR.active(context.scene)
    if rig is None:
        return ""
    sp = TR.draft(rig)
    return S.count_words(sp) if len(sp["sets"]) > (0 if sp.get("mode") == S.FIXED else 1) else ""


def _sets(layout, context):
    from .ui_setup import done_line
    rig = _need_machine(layout, context)
    if rig is None:
        return
    sp = TR.draft(rig)
    wrap(layout, context, "A set is what hangs on one pivot of the frame: one track, two or more. A set that is missing: "
                          "click its parts in the main window, then press Add clicked as a set.", icon="INFO")
    col = layout.column(align=True)
    for i, (s, item) in enumerate(zip(sp["sets"], rig.sets)):
        row = col.row(align=True)
        split = row.split(factor=0.62, align=True)
        split.prop(item, "name", text="")
        split.label(text=plural(len(s["tracks"]), "track"))
        _show(row, s["parts"])
        row.operator("fresing.trackset_drop", text="", icon="X").index = i
    if not sp["sets"]:
        ui.hint(layout, context, "No sets yet.")
    big(layout, "fresing.trackset_add", "Add clicked as a set", "ADD")
    col = layout.column(align=True)
    col.operator("fresing.trackset_find", text="Find them again", icon="VIEWZOOM")
    col.operator("fresing.trackset_turn", text="Front is the other end", icon="ARROW_LEFTRIGHT")
    text = _sets_done(context)
    if text:
        done_line(layout, context, text)


def _pivots_done(context) -> str:
    rig = TR.active(context.scene)
    if rig is None or not _sets_done(context):
        return ""
    if TR.draft(rig).get("mode") == S.FIXED:
        return "No pivots: both tracks are fast in the frame"
    n = sum(1 for s in TR.draft(rig)["sets"] if s.get("from") != "middle")
    m = len(rig.sets) - n
    return f"{plural(n, 'pivot')} on a pin" + (f", {m} in the middle" if m else "") if n else \
        f"{plural(m, 'pivot')} in the middle of the tracks"


def _pivots(layout, context):
    from .ui_setup import done_line
    rig = _need_machine(layout, context)
    if rig is None:
        return
    sp = TR.draft(rig)
    wrap(layout, context, "The point where the frame rests on a set and the set tilts. The app takes the pin that goes "
                          "through both. Wrong? Click the pin in the main window, then press the pipette of its set.",
         icon="INFO")
    fast = sp.get("mode") == S.FIXED
    if fast:
        ui.hint(layout, context, "This machine has none: step 4 says 'No pivots'. Has it one? Choose 'Rests on its sets' there.")
    col = layout.column(align=True)
    col.enabled = not fast
    for i, s in enumerate(sp["sets"]):
        row = col.row(align=True)
        split = row.split(factor=0.40, align=True)
        split.label(text=s["name"], translate=False)
        split.label(text="none" if fast else f"{FROM.get(s.get('from'), '')}, {ut.m(s['pivot'][2], 2)} up", translate=False)
        op = row.operator("fresing.trackset_pivot", text="", icon="EYEDROPPER")
        op.index, op.clear = i, False
        sub = row.row(align=True)
        sub.enabled = s.get("from") == "clicked"
        op = sub.operator("fresing.trackset_pivot", text="", icon="X")
        op.index, op.clear = i, True
    if not sp["sets"]:
        ui.hint(layout, context, "No sets yet: step 2.")
    text = _pivots_done(context)
    if text:
        done_line(layout, context, text)


def _tilt_done(context) -> str:
    rig = TR.active(context.scene)
    if rig is None or not _sets_done(context):
        return ""
    return ("The frame rests on its sets", "The frame stays level", "No pivots: the machine lies as its tracks lie")[
        TR.level_get(rig)]


def _tilt(layout, context):
    rig = _need_machine(layout, context)
    if rig is None:
        return
    sp = TR.draft(rig)
    wrap(layout, context, "How far each set tilts, both ways. Tilt = forwards and backwards, Side = left and right.",
         icon="INFO")
    fast = sp.get("mode") == S.FIXED
    col = layout.column(align=True)
    col.enabled = not fast
    if sp["sets"]:
        split = col.split(factor=0.36, align=True)
        split.label(text="")
        head = split.row(align=True)
        head.label(text="Tilt ±")
        head.label(text="Side ±")
    for i, item in enumerate(rig.sets):
        split = col.split(factor=0.36, align=True)
        split.label(text=item.name, translate=False)
        row = split.row(align=True)
        row.prop(item, "tilt", text="")
        row.prop(item, "side", text="")
    if len(rig.sets) > 1:
        row = layout.row()
        row.enabled = not fast
        row.operator("fresing.trackset_same", text=f"All as {rig.sets[0].name}", icon="DUPLICATE")
    gap(layout)
    layout.label(text="The frame")
    layout.column(align=True).prop(rig, "level", expand=True)            # (three beside each other are cut off)
    level = sp.get("mode") == S.LEVEL
    col = layout.column()
    col.enabled = not fast
    units_fields.prop(col, rig, "stroke", "Cylinder stroke ±" if level else "Play at a pivot ±")
    ui.hint(layout, context, "Both tracks are fast in the frame: it climbs over a stone, balances on it and tips over slowly."
            if fast else "Each set goes up and down with the ground on its own cylinder." if level else
            "Four pivots rarely lie in one plane: the frame lies as flat over them as it can, and each set takes up the rest.")


def _tens_done(context) -> str:
    rig = TR.active(context.scene)
    if rig is None or not _sets_done(context):
        return ""
    n = sum(S.has_tens(s) for s in TR.draft(rig)["sets"])
    return f"{plural(n, 'set')} with a hydraulic tensioner" if n else "No hydraulic tensioners"


TENS_ROWS = (("wheels", "Wheel that slides", "the one that does not drive"), ("rods", "Its fork and rod", "none clicked"),
             ("barrels", "The barrel (stays)", "none clicked"))


def _tens(layout, context):
    rig = _need_machine(layout, context)
    if rig is None:
        return
    sp = TR.draft(rig)
    wrap(layout, context, "Has the machine a hydraulic cylinder that keeps its tracks tight? Tick its sets. Over a stone the end wheel "
                          "that does not drive then gives way inwards, and the cylinder pushes it out again after it.", icon="INFO")
    col = layout.column(align=True)
    if sp["sets"]:
        split = col.split(factor=0.40, align=True)
        split.label(text="")
        head = split.row(align=True)
        head.label(text="Stroke")
        head.label(text="Soft – firm")
    for item in rig.sets:
        split = col.split(factor=0.40, align=True)
        split.prop(item, "tens", text=item.name, translate=False)
        row = split.row(align=True)
        row.enabled = item.tens
        units_fields.prop(row, item, "tens_stroke", "")
        row.prop(item, "tens_push", text="", slider=True)
    if not sp["sets"]:
        ui.hint(layout, context, "No sets yet: step 2.")
    if len(rig.sets) > 1:
        layout.operator("fresing.trackset_tens_same", text=f"All as {rig.sets[0].name}", icon="DUPLICATE")
    gap(layout)
    layout.label(text="Its parts: click them for all tracks, then the pipette")
    col = layout.column(align=True)
    for what, words, none in TENS_ROWS:
        keys = [k for s in sp["sets"] for k in S.tens_of(s)[what]]
        row = col.row(align=True)
        split = row.split(factor=0.44, align=True)
        split.label(text=words)
        split.label(text=f"{plural(len(keys), 'part')} clicked" if keys else none)
        sub = row.row(align=True)
        sub.enabled = bool(keys)
        _show(sub, keys)
        op = row.operator("fresing.trackset_tens_parts", text="", icon="EYEDROPPER")
        op.what, op.clear = what, False
        sub = row.row(align=True)
        sub.enabled = bool(keys)
        op = sub.operator("fresing.trackset_tens_parts", text="", icon="X")
        op.what, op.clear = what, True
    ui.hint(layout, context, "A track the app made needs no clicks: it draws its own cylinder when you press Set it up.")


def _try_done(context) -> str:
    rig = TR.active(context.scene)
    if rig is None or not TR.is_made(rig) or TR.is_stale(rig):
        return ""
    return f"{rig.name} is set up"


def draw_try(layout, context, rig) -> None:
    """Try it: Forward and a tilt per set. Always the same rows; greyed with the reason above them."""
    from .ui_motion import _value_row
    scene = context.scene
    why = TR.why_not(scene, rig)
    head = layout.row()
    head.alert = bool(why) and TR.is_stale(rig)
    head.label(text=why or "Try it", icon="INFO" if why else "PLAY")
    sp = TR.spec(rig)
    js = TR.joints_of(scene, rig) if TR.is_made(rig) else {}
    col = layout.column(align=True)
    col.enabled = not why
    units_fields.prop(col, rig, "forward", "Forward")
    col.separator(factor=0.5)
    for i, s in enumerate(sp["sets"]):
        for key, words in ((f"s{i}.tilt", "tilt"), (f"s{i}.side", "side")):
            if key in js:
                _value_row(col, js[key], f"{s['name']} {words}")
    row = layout.row()
    row.enabled = not why
    row.operator("fresing.trackset_start", icon="LOOP_BACK")


def _check(layout, context):
    from .ui_setup import done_line
    scene = context.scene
    rig = _need_machine(layout, context)
    if rig is None:
        return
    notes = _kept(scene, rig, "notes", lambda: TR.notes(scene, rig))
    bad = [n for n in notes if n.bad]
    for n in bad:
        wrap(layout, context, n.text, icon="ERROR", alert=True)
    for n in notes:
        if not n.bad:
            wrap(layout, context, n.text, icon="INFO")
    if not bad:
        done_line(layout, context, f"{S.count_words(TR.draft(rig))}: everything fits")
    col = layout.column()
    col.enabled = not bad
    big(col, "fresing.trackset_make", "Set it up again" if TR.is_made(rig) else "Set it up", ICON)
    if TR.is_made(rig):
        gap(layout)
        draw_try(layout.box(), context, rig)
        ui.hint(layout, context, f"To drive it through a scene: {where('FRESING_PT_drive')}. Its sets then lie on the ground and "
                                 "its tracks run by themselves.")


SETUPS = {KIND: ("Set up a tracked machine", [("The frame", _frame), ("The sets", _sets), ("The pivots", _pivots),
                                             ("How far they tilt", _tilt), ("Track tensioners", _tens),
                                             ("Check and try", _check)])}
CHECKS = {KIND: [_frame_done, _sets_done, _pivots_done, _tilt_done, _tens_done, _try_done]}
KIND_ICONS = {KIND: ICON}


# ---------------------------------------------------------------------------------------------------------------------
# 4 Motion > Machines on track sets
# ---------------------------------------------------------------------------------------------------------------------

class FRESING_UL_track_rides(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon=ICON)
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        if item.top is None or TR.is_stale(item):
            sub.alert = True
            sub.label(text="check", icon="ERROR")
        elif not TR.is_made(item):
            sub.label(text="not set up")
        else:
            sub.label(text="", icon="CHECKMARK")


class FRESING_PT_track_sets(_Panel, bpy.types.Panel):
    bl_label = "Machines on track sets"
    bl_parent_id = "FRESING_PT_motion"
    bl_options = {"DEFAULT_CLOSED"}

    @classmethod
    def poll(cls, context):
        return _has_project(context)

    def draw_header(self, context):
        self.layout.label(icon=ICON)

    def draw_header_preset(self, context):
        its = TR.rigs(context.scene)
        bad = sum(1 for r in its if r.top is None or TR.is_stale(r))
        header_status(self.layout, f"{bad} of {len(its)}" if bad else str(len(its)) if len(its) else "none", alert=bool(bad),
                      limit=11)

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        s = scene.fresing
        steps(layout, context, [f"Add its tracks in {where('FRESING_PT_tracks')}",
                                "Press 'Set up a tracked machine…' and click its frame: the sets and their pivots are found",
                                f"Give it a drive in {where('FRESING_PT_drive')}, or move it with a joint: at Build & play every "
                                "set lies on the ground and every track runs"],
              key="fr_how_tracksets", used=bool(len(s.track_rides)))
        gap(layout)
        if not len(s.track_rides):
            big(layout, "fresing.trackset_setup", "Set up a tracked machine…", ICON, BIG).new = True
            return
        row = layout.row()
        row.template_list("FRESING_UL_track_rides", "", s, "track_rides", s, "track_rides_index",
                          rows=list_rows(len(s.track_rides), 2, 6))
        col = row.column(align=True)
        col.operator("fresing.trackset_setup", text="", icon="ADD").new = True
        col.operator("fresing.trackset_remove", text="", icon="REMOVE")
        col.operator("fresing.trackset_show", text="", icon="RESTRICT_SELECT_OFF")
        rig = TR.active(scene)
        big(layout, "fresing.trackset_setup", "Change its set-up…" if rig is not None else "Set up a tracked machine…", ICON)
        if rig is None:
            return
        gap(layout)
        draw_try(layout, context, rig)
        ui.hint(layout, context, rig.last or "After Build & play this says how far each set moved at its pivot.")


CLASSES = (FRESING_UL_track_rides, FRESING_PT_track_sets)
