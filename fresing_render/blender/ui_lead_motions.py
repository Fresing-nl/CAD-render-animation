"""What lead motions look like (task 0309): the **Lead motions ▾** drop-down on the top bar, the same rows in the Keep
open window, the editor (Edit lead motions…, a function window) and the Lead motion step's settings in 6 Animation.

The drop-down is a popover on the top bar, right of the Fresing menu (``ui_topbar.py`` draws it with the menu). The top
bar is drawn in every workspace and in the Client view (lock.py draws Blender's menus there too), so it is one click away
everywhere – the place the task's mock-ups compared it with (the 3D view's header, a corner of the 3D view) is in the
report. One row per lead motion: its name (and "moved by …" when another lead motion or a hand moved its joints
since), a slider with the ends labelled (the joint's own values when it moves one joint), ▶ and + Add to animation.
Task 0480g: under them the project's exploded views, one slider each (``xview_client.draw``) – a view is not a joint.
"""

from __future__ import annotations

import textwrap

import bpy

from ..core import lead_motions as core
from ..core.words import plural
from . import lead_motions, ui_lifting_multi

UNITS_X = 20                         # the drop-down's width (UI units)


def _end_labels(scene, lm) -> tuple[str, str]:
    rows = lead_motions.to_core(lm).rows
    return core.end_labels(rows, lambda j, v: lead_motions.unit_text(scene, j, v))   # a composite: 0 % / 100 %


CHIP_CHARS = 14                       # a stop chip's name is cut here; its tooltip has the whole name
CHIPS_PER_ROW = 3


def _stop_chips(box, lm, i: int) -> None:
    """Task 0572d (pick 6): the named stops as small buttons under the slider; a click plays there at the lead
    motion's own pace. The chip of the stop the slider stands at is pressed. Reads only."""
    n = len(lm.stops)
    if not n:
        return
    flow = box.grid_flow(row_major=True, columns=min(n, CHIPS_PER_ROW), even_columns=False, even_rows=False, align=True)
    for st in lm.stops:
        text = st.name if len(st.name) <= CHIP_CHARS else st.name[:CHIP_CHARS - 1] + "\u2026"
        op = flow.operator("fresing.lead_play_to_stop", text=text, depress=abs(lm.position - st.at) < 0.05)
        op.index = i
        op.stop = st.name


def draw_menu(layout, context, in_window: bool = False) -> None:
    """The rows of the drop-down (and of the Keep open window)."""
    scene = context.scene
    s = scene.fresing
    from . import workspaces
    locked = workspaces.locked(scene)
    col = layout.column()
    from . import ops_screens, xview_client
    if not len(s.lead_motions):
        if not (locked and len(s.exploded_views)):
            col.label(text="No lead motions yet: one slider per function of the machine.", icon="INFO")
        if not locked:
            col.operator("fresing.lead_make_one", text="Make one…", icon="ADD")
        xview_client.draw(col, context)        # task 0480g: the exploded views, beside the lead motions
        ops_screens.draw_pause(col, context)   # task 0579f: one Pause / Play of all screens
        return
    hidden = 0
    for i, lm in enumerate(s.lead_motions):
        if not lm.in_menu:                      # task 0572d (pick 9): only "Show in the menu" ones are listed
            hidden += 1
            continue
        box = col.box() if not in_window else col.column()
        head = box.row(align=True)
        head.label(text=("\u25c6 " if any(r.kind == "LEAD" for r in lm.rows) else "") + lm.name, icon="CON_ACTION")
        note = lead_motions.status(scene, lm)
        if not lead_motions.usable(scene, lm):
            note = "no joint it can move"
        if note:
            sub = head.row()
            sub.alignment = "RIGHT"
            sub.alert = note == "no joint it can move"
            sub.label(text=note)
        row = box.row(align=True)
        lo, hi = _end_labels(scene, lm)
        a = row.row()
        a.ui_units_x = 3
        a.alignment = "RIGHT"
        a.label(text=lo)
        row.prop(lm, "position", text="", slider=True)
        b = row.row()
        b.ui_units_x = 3
        b.label(text=hi)
        op = row.operator("fresing.lead_play", text="", icon="PLAY_REVERSE" if lm.position >= 99.95 else "PLAY")
        op.index = i
        if not locked:                          # task 0333: nothing greyed in the Client view
            op = row.operator("fresing.lead_add_step", text="", icon="ADD")
            op.index = i
        ui_lifting_multi.draw_shares(box, scene, lm)    # task 0610: a multi-crane lift's share bars (read-only)
        _stop_chips(box, lm, i)
    if hidden:
        r = col.row(align=True)
        r.label(text=f"{hidden} more not shown", icon="HIDE_ON")
        if not locked:
            r.operator("fresing.lead_edit", text="Edit lead motions…")
    if len(s.exploded_views):                  # task 0480g: the exploded views, beside the lead motions (not joints)
        col.separator()
        xview_client.draw(col, context)
    col.separator()
    ops_screens.draw_pause(col, context)       # task 0579f: one Pause / Play of all screens
    row = col.row(align=True)
    row.operator("fresing.lead_back_to_start", text="Back to start", icon="LOOP_BACK")
    if not in_window:
        row.operator("fresing.lead_keep_open", text="Keep open", icon="WINDOW")
    if locked:
        return
    col.operator("fresing.lead_and_back", text="And back again", icon="LOOP_BACK")       # task 0852e
    row = col.row(align=True)
    row.operator("fresing.lead_show_all", text="Show every function", icon="SEQUENCE")
    row.operator("fresing.lead_edit", text="Edit lead motions…", icon="PREFERENCES")


class TOPBAR_PT_fresing_lead(bpy.types.Panel):
    """The Lead motions drop-down on the top bar"""

    bl_space_type = "TOPBAR"
    bl_region_type = "HEADER"
    bl_label = "Lead motions"
    bl_ui_units_x = UNITS_X

    def draw(self, context):
        DRAWN["menu"] += 1
        self.layout.label(text="Lead motions: one slider per function", icon="CON_ACTION")
        draw_menu(self.layout, context)


DRAWN = {"menu": 0, "button": 0}     # how often the drop-down and its button were drawn (tests)
HIDE = [False]                       # the real-app test finds the button by drawing the top bar without it once


def draw_button(layout, context, *, compact=False) -> None:
    """The top bar's button (``ui_topbar`` calls it right after the Fresing menu)."""
    DRAWN["button"] += 1
    if HIDE[0]:
        return
    layout.popover(panel=TOPBAR_PT_fresing_lead.__name__, text="" if compact else "Lead motions", icon="CON_ACTION")


# ---------------------------------------------------------------------------
# the editor
# ---------------------------------------------------------------------------

class FRESING_UL_lead_motions(bpy.types.UIList):
    """The lead motions, in the order of the menu"""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.row(align=True)
        row.prop(item, "name", text="", emboss=False, icon="CON_ACTION")
        bad = sum(1 for r in item.rows if lead_motions.row_problem(context.scene, r, item))
        sub = row.row()
        sub.alignment = "RIGHT"
        sub.alert = bad > 0
        sub.label(text=lead_motions.rows_words(item) + (f", {bad} left out" if bad else ""))


class FRESING_UL_lead_rows(bpy.types.UIList):
    """The joints of a lead motion: value at 0 % → at 100 %, and its part of the slider"""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        scene = context.scene
        row = layout.row(align=True)
        why = lead_motions.row_problem(scene, item, data)
        child = lead_motions.is_child(item)       # task 0572b: a row that runs another lead motion
        name = row.row()
        name.alert = bool(why)
        name.label(text=(item.child if child else item.joint) or "?",
                   icon="ERROR" if why else ("CON_ACTION" if child else "CON_PIVOT"))
        sub = row.row()
        sub.alignment = "RIGHT"
        sub.alert = bool(why)
        if why:
            sub.label(text=why)
        elif child:
            sub.label(text=f"{item.child_from:.0f} → {item.child_to:.0f} %   {item.start:.0f}–{item.end:.0f} %   "
                           f"stage {item.stage}")
        else:
            a = lead_motions.unit_text(scene, item.joint, item.v0)
            b = lead_motions.unit_text(scene, item.joint, item.v1)
            sub.label(text=f"{a} → {b}   {item.start:.0f}–{item.end:.0f} %   stage {item.stage}")


def test_text(scene) -> str:
    """The editor's Test button: it says first when it will take a built animation off (task 0460, B4 row 24)."""
    from . import animation
    return "Test (takes the Build off)" if animation.has_keys(scene) else "Test"


NO_WARNINGS = "No warnings: no joint is moved by two bars at once, nothing jumps."


def draw_editor(layout, context) -> None:
    """The lead motions window's page (task 0309; task 0572c's order): the list, the picked one, its rows, the bars'
    buttons with the warning line, the picked row's details, the stops, the other ways to give it joints. The strip of
    bars is the window's bottom area (``lead_strip``)."""
    from . import ui
    scene = context.scene
    s = scene.fresing
    col = layout.column()
    col.label(text="One slider per function: the Lead motions menu on the top bar lists them in this order.")
    row = col.row()
    row.template_list("FRESING_UL_lead_motions", "", s, "lead_motions", s, "lead_index", rows=4)
    side = row.column(align=True)
    plus = side.column(align=True)
    plus.active = MARK[0] != "new"         # (a real-app test finds the button greyed once: tools/ui_test_lead_first.py)
    plus.operator("fresing.lead_new", text="", icon="ADD")
    side.operator("fresing.lead_remove", text="", icon="REMOVE")
    side.separator()
    side.operator("fresing.lead_move", text="", icon="TRIA_UP").direction = "UP"
    side.operator("fresing.lead_move", text="", icon="TRIA_DOWN").direction = "DOWN"
    lm = lead_motions.active(scene)
    _strip_follows(scene, lm)
    if lm is None:
        col.label(text="Press + for a new lead motion.", icon="INFO")
        return
    box = col.box()
    box.prop(lm, "name", text="Name")
    box.prop(lm, "description", text="Description")
    r = box.row(align=True)
    r.prop(lm, "seconds", text="Seconds for ▶")
    r.prop(lm, "position", text="Now", slider=True)
    box.prop(lm, "in_menu")                # task 0572d (pick 9): shown in the Lead motions menu
    _pace_row(box, scene, lm)
    r = box.row(align=True)                # its own row: the longer text when a Build stands fits
    # task 0460 (B4 row 24): Test moves the model, so a built animation comes off – the button says so first
    r.operator("fresing.lead_test", text=test_text(scene), icon="PLAY").index = s.lead_index

    # its rows: joints and lead motions (task 0572c: each a bar in the strip below)
    ui.gap(col)
    col.label(text=f"Rows of '{lm.name}' – each is a bar in the strip below:", icon="SEQ_STRIP_DUPLICATE")
    row = col.row()
    row.template_list("FRESING_UL_lead_rows", "", lm, "rows", lm, "rows_index", rows=3)
    side = row.column(align=True)
    # task 0695 (0664 row 6, pick 3): + picks a joint, as Add does a lead motion – a new lead motion from a joint in
    # three clicks (+ above, this +, the joint); the fold below keeps the poses and the recording
    plus = side.column(align=True)
    plus.active = MARK[0] != "rows"
    plus.menu(FRESING_MT_lead_pick_joint.bl_idname, text="", icon="ADD")
    side.operator("fresing.lead_row_remove", text="", icon="REMOVE")
    side.separator()
    side.operator("fresing.lead_row_move", text="", icon="TRIA_UP").direction = "UP"
    side.operator("fresing.lead_row_move", text="", icon="TRIA_DOWN").direction = "DOWN"
    draw_bars(col, context, scene, lm)
    if 0 <= lm.rows_index < len(lm.rows):
        _row_details(col, scene, s, lm, lm.rows[lm.rows_index])
    _stops(col, lm)

    # the other ways to give it joints, and the stages (folded once it has rows)
    ui.gap(col)
    body = ui.fold(col, "fr_lead_more", "More ways to give it joints", icon="CON_PIVOT", closed=bool(len(lm.rows)))
    if body is not None:
        _more_ways(body, s)


def _strip_follows(scene, lm) -> None:
    """The strip draws what the page shows: when the rows (or the picked one) differ from its last drawing, again."""
    from . import lead_strip
    try:
        if lead_strip.STATE.get("drawn_key") != lead_strip.shown_key(scene, lm):
            lead_strip.redraw()
    except Exception:  # noqa: BLE001 – the page never fails for the strip
        pass


def _pace_row(box, scene, lm) -> None:
    """ "With each lead motion it runs at its own pace: 20.0 s [Use]" – always there (the panel stays still), greyed
    without a child bar. Task 0786 (0764 gap 3): the line says what the seconds are – how long ▶ would take if no lead
    motion it runs went faster than its own Seconds for ▶ (Use puts them into Seconds for ▶)."""
    r = box.row(align=True)
    kids = any(lead_motions.is_child(x) for x in lm.rows)
    text = pace_text(scene, lm) if kids else PACE_NONE
    lab = r.row()
    lab.active = kids
    lab.label(text=text, icon="TIME")
    r.operator("fresing.lead_use_pace", text="Use")


PACE_NONE = "With each lead motion it runs at its own pace: – (it runs none)"


def pace_text(scene, lm) -> str:
    secs = core.natural_seconds(lead_motions.to_core(lm), lead_motions.lib_of(scene))
    return f"With each lead motion it runs at its own pace: {secs:.1f} s"


def warning_line(scene, lm) -> tuple[str, bool, str, tuple]:
    """(text, red, tooltip with all of them, (i, j) for Put it after or ()) of the warning line (task 0572c)."""
    from . import lead_strip
    warn = lead_strip.warnings(scene, lm)
    refused = lead_strip.refusal(lm)
    if refused:
        return refused, True, refused, ()
    if not warn:
        return NO_WARNINGS, False, NO_WARNINGS, ()
    return warn[0], True, "\n".join(warn), lead_strip.put_after_pair(scene, lm)


MARK = [""]                                # "new" / "rows": that + drawn greyed, for a real-app test to find it


def stop_recording_text(n: int) -> str:
    """The Record bars button while it records: "Stop recording (1 slider)" (task 0695: was "1 sliders")."""
    return f"Stop recording ({plural(n, 'slider')})"


def draw_bars(col, context, scene, lm) -> None:
    """The bars' buttons (task 0572c, study 0572 picks 2–5, 7, 10) and the warning line, always there."""
    from . import form_window, lead_strip, ui
    d = form_window.data("fresing.lead_edit", context)
    box = col.box()
    r = box.row(align=True)
    r.operator("fresing.lead_bars", text="All at once").do = "ALL"
    op = r.operator("fresing.lead_bars", text="One after another")
    op.do = "SEQ"
    op.pace = bool(getattr(d, "pace", True))
    r = box.row(align=True)
    if d is not None:
        r.prop(d, "pace")
    r.prop(scene.fresing, "lead_overlap", text="Overlap")
    r = box.row(align=True)
    op = r.operator("fresing.lead_bars", text="Add pause after", icon="PAUSE")
    op.do = "PAUSE"
    op.size = float(getattr(d, "pause", 10.0))
    if d is not None:
        r.prop(d, "pause", text="")
    r = box.row(align=True)
    if d is not None:                      # task 0786: its search lists only what Add takes (never this one itself)
        r.prop(d, "child", text="", icon="CON_ACTION")
    r.operator("fresing.lead_add_child", text="Add", icon="ADD").child = getattr(d, "child", "")
    r = box.row(align=True)
    if lead_strip.recording() == lm.name:
        n = len({e[1] for e in lead_strip.REC["events"]})
        r.operator("fresing.lead_record_bars", text=stop_recording_text(n), icon="CHECKMARK",
                   depress=True).stop = True
    else:
        r.operator("fresing.lead_record_bars", text="Record bars", icon="REC")
    r.operator("fresing.lead_way_back", text="Make the way back", icon="LOOP_BACK")
    if lead_strip.recording() == lm.name:
        ui.hint(box, context, "Recording: drag the sliders of the lead motions it should run (Lead motions on the top "
                              "bar, or Keep open), then Stop recording.")
    text, red, tip, after = warning_line(scene, lm)
    # always two lines and the buttons' row, whatever it says: the panel stays still
    lines = textwrap.wrap(text, ui._chars_per_line(context, 40)) or [""]
    if len(lines) > 2:
        lines = [lines[0], textwrap.shorten(" ".join(lines[1:]), ui._chars_per_line(context, 40), placeholder=" …")]
    lab = box.column(align=True)
    lab.alert = red
    for k in range(2):
        lab.label(text=lines[k] if k < len(lines) else "",
                  icon=("ERROR" if red else "CHECKMARK") if k == 0 else "BLANK1")
    line = box.row(align=True)
    more = len(lead_strip.warnings(scene, lm)) - 1 if not lead_strip.refusal(lm) else 0
    sub = line.row(align=True)
    sub.active = more > 0 or len(lines) > 1
    sub.operator("fresing.lead_warnings", text=f"+{more} more" if more > 0 else "All warnings")
    sub = line.row(align=True)
    sub.enabled = bool(after)
    op = sub.operator("fresing.lead_bars", text="Put it after")
    op.do = "AFTER"
    if after:
        op.i, op.j = after[0], after[1]


def _row_details(col, scene, s, lm, rr) -> None:
    from . import joints
    box = col.box()
    child = lead_motions.is_child(rr)          # task 0572b: a row that runs another lead motion (0572c: bars)
    if child:
        box.prop_search(rr, "child", s, "lead_motions", text="Lead motion", icon="CON_ACTION")
    else:
        box.prop_search(rr, "joint", s, "joints", text="Joint")
    why = lead_motions.row_problem(scene, rr, lm)
    if why:
        w = box.row()
        w.alert = True
        w.label(text=f"This row is left out: {why}", icon="ERROR")
    if child:
        r = box.row(align=True)
        r.prop(rr, "child_from", text="From")
        r.prop(rr, "child_to", text="To")
        r.operator("fresing.lead_backwards", text="Backwards", icon="ARROW_LEFTRIGHT")
    else:
        j = joints.find(scene, rr.joint)
        suffix = "angle" if j is None or j.kind == "ROTATE" else "dist"
        r = box.row(align=True)
        r.prop(rr, f"v0_{suffix}", text="At 0 %")
        r.operator("fresing.lead_row_here", text="", icon="EYEDROPPER").end = "V0"
        r = box.row(align=True)
        r.prop(rr, f"v1_{suffix}", text="At 100 %")
        r.operator("fresing.lead_row_here", text="", icon="EYEDROPPER").end = "V1"
    r = box.row(align=True)
    r.prop(rr, "start", text="Starts at")
    r.prop(rr, "end", text="Ends at")
    r = box.row(align=True)
    r.prop(rr, "easing", text="")
    r.prop(rr, "stage", text="Stage")


def _stops(col, lm) -> None:
    """The stops (task 0572c; 0572b's data): name and place each, Add stop at Now, Stops at the bar ends, Remove."""
    box = col.box()
    box.label(text=f"Stops on its slider ({len(lm.stops)}): ticks on the strip's ruler", icon="BOOKMARKS")
    for k, st in enumerate(lm.stops):
        r = box.row(align=True)
        r.prop(st, "name", text="")
        r.prop(st, "at", text="At")
        r.operator("fresing.lead_stop_remove", text="", icon="X").index = k
    r = box.row(align=True)
    r.operator("fresing.lead_stop_add", text="Add stop at Now", icon="ADD")
    r.operator("fresing.lead_bars", text="Stops at the bar ends").do = "STOPS"


def _more_ways(col, s) -> None:
    """From two poses, Record joints, Pick a joint (task 0309's three ways) and Order by stages."""
    from . import ui
    box = col.box()
    box.label(text="From two poses (4 Motion > Poses): start = 0 %, end = 100 %")
    r = box.row(align=True)
    r.prop_search(s, "lead_pose_a", s, "poses", text="Start")
    r.prop_search(s, "lead_pose_b", s, "poses", text="End")
    box.operator("fresing.lead_from_poses", icon="ARMATURE_DATA")
    box = col.box()
    if lead_motions.recording(s.id_data):
        box.label(text="Recording: move the joints to where the motion ends, then Set end", icon="REC")
    else:
        box.label(text="Record: machine where it starts → Set start, move the joints → Set end")
    r = box.row(align=True)
    r.operator("fresing.lead_record_start", icon="REC")
    r.operator("fresing.lead_record_end", icon="CHECKMARK")
    box = col.box()
    box.label(text="Pick a joint, then type its values below")
    r = box.row(align=True)
    r.prop_search(s, "lead_pick", s, "joints", text="", icon="CON_PIVOT")
    r.operator("fresing.lead_row_add", icon="ADD")
    ui.gap(col)
    box = col.box()
    box.label(text="Order the joints: give each joint a stage (1 first, then 2 …)", icon="SORTTIME")
    r = box.row(align=True)
    r.prop(s, "lead_overlap", text="Overlap")
    r.operator("fresing.lead_stages", icon="SORTTIME")


# ---------------------------------------------------------------------------
# the step in 6 Animation
# ---------------------------------------------------------------------------

def draw_step(context, box, scene, a, b) -> None:
    from .ui import split_props, wrap
    s = scene.fresing
    if not len(s.lead_motions):
        wrap(box, context, "No lead motions yet: make them with Lead motions on the top bar (Edit lead motions…)",
             icon="INFO", inset=12)
        box.operator("fresing.lead_make_one", text="Make one…", icon="ADD")
        return
    col = split_props(box)
    col.prop_search(b, "lead", s, "lead_motions", text="Lead motion", icon="CON_ACTION")
    lm = s.lead_motions.get(b.lead)
    if lm is None:
        return
    col = split_props(box)
    col.prop(b, "lead_use_from", text="From where it is")
    if not b.lead_use_from:
        col.prop(b, "lead_from", text="From")
    r = col.row(align=True)
    to = r.row(align=True)
    to.active = not b.lead_stop                   # task 0572b: a stop picked: the step goes there, not to the %
    to.prop(b, "lead_to", text="To")
    if len(lm.stops) or b.lead_stop:
        st = r.row(align=True)
        st.alert = bool(b.lead_stop) and lm.stops.get(b.lead_stop) is None
        st.prop_search(b, "lead_stop", lm, "stops", text="", icon="BOOKMARKS")
    lib = lead_motions.lib_of(scene)
    names = [j.name for j in lead_motions.usable(scene, lm, lib)]
    bad = [n for n, _w in lead_motions.left_out(scene, lm, lib)]
    if names:
        wrap(box, context, "Moves " + ", ".join(dict.fromkeys(names)), icon="CON_PIVOT", inset=12)
        # task 0460 (B4 row 3): where the step starts and which earlier step it takes over – always this line, so
        # the panel stays still and the note is there before Build
        text, warn = lead_motions.start_note(scene, a, b)
        if text:
            wrap(box, context, text, icon="ERROR" if warn else "TRACKING_FORWARDS", alert=warn, inset=12)
    if bad:
        wrap(box, context, "Left out (missing or following another joint): " + ", ".join(bad), icon="ERROR",
             alert=True, inset=12)
    others = _same_joint_steps(a, b, set(names))
    if others:
        wrap(box, context, f"'{others[0]}' moves the same joints at the same time: the later-starting step takes "
             "over from its start", icon="ERROR", alert=True, inset=12)
    box.operator("fresing.lead_and_back", text="And back again", icon="LOOP_BACK")       # task 0852e


def _same_joint_steps(anim, b, names: set) -> list:
    """Labels of other steps that move one of these joints while ``b`` runs."""
    from . import animation
    out = []
    t0, t1 = b.start, b.start + b.duration
    scene = anim.id_data
    for x in anim.blocks:
        if x == b or not x.enabled or animation.block_end(x) <= t0 or x.start >= t1:
            continue
        moved = set()
        if x.kind in ("JOINT", "MOTOR"):
            moved = {x.joint}
        elif x.kind == "LEAD":
            lm = scene.fresing.lead_motions.get(x.lead)
            moved = set(lead_motions.leaf_joints(scene, lm)) if lm is not None else set()
        if moved & names:
            out.append(animation.block_label(x))
    return out


class FRESING_MT_lead_pick_joint(bpy.types.Menu):
    """Adds a joint as a row of this lead motion: from where it is now to its upper limit. Type to search the list"""

    bl_idname = "FRESING_MT_lead_pick_joint"
    bl_label = "Add a joint"
    bl_description = ("Adds a joint as a row of this lead motion: from where it is now to its upper limit. Pick it "
                      "in the list (type to search), then change its values and its part of the slider below")
    bl_options = {"SEARCH_ON_KEY_PRESS"}

    def draw(self, context):
        layout = self.layout
        lm = lead_motions.active(context.scene)
        used = {r.joint for r in lm.rows} if lm is not None else set()
        free = lead_motions.free_joints(context.scene)
        if not free:
            layout.label(text="No joints yet: make them in 4 Motion > Joints", icon="INFO")
            return
        for j in free:
            icon = "CHECKMARK" if j.name in used else ("DRIVER_ROTATIONAL_DIFFERENCE" if j.kind == "ROTATE"
                                                       else "ARROW_LEFTRIGHT")
            layout.operator("fresing.lead_row_pick", text=j.name, icon=icon).joint = j.name


CLASSES = (TOPBAR_PT_fresing_lead, FRESING_UL_lead_motions, FRESING_UL_lead_rows, FRESING_MT_lead_pick_joint)
