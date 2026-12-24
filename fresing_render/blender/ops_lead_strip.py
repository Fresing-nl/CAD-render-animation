"""The edit window's strip and its buttons (task 0572c; study 0572 picks 2, 3, 4, 5, 7, 10).

``fresing.lead_bar_drag`` sits first in the "Text" keymap (left mouse press); outside the lead motions window's strip
its poll is False and the press goes to Blender as before. A press on a bar selects its row (the page shows its
details) and drags it; on a stop's tick it drags the stop; on the ruler it drags the slider (the model follows,
children too). The rows change while the mouse moves – the model follows live through ``lead_motions.apply``,
once per move – and the drag is ONE undo step at the release. Esc / right mouse put it back.

``fresing.lead_bar_hover`` (mouse moves in "Text", passes every move on): the outline, the cursor and the hover line.

The page's buttons (``ui_lead_motions.draw_editor``): ``fresing.lead_bars`` (All at once, One after another, Add pause
after, Put it after, Stops at the bar ends), ``fresing.lead_add_child`` (Add, with the loop refusal on the warning line),
``fresing.lead_way_back``, ``fresing.lead_record_bars``, ``fresing.lead_use_pace`` ("At each one's own pace: n s
[Use]"), ``fresing.lead_backwards`` and the stops' ``fresing.lead_stop_add`` / ``fresing.lead_stop_remove``. Each is
thin over 0572a's core and 0572b's ``set_rows`` / ``set_stops`` / ``add_child_row``, one undo step each.
"""

from __future__ import annotations

import time

import bpy

from ..core import lead_motions as core
from ..core import lead_strip as S
from . import lead_motions, lead_strip


def _lm(context):
    return lead_motions.active(context.scene)


def _redraw_window(context) -> None:
    """The page (row details, the warning line) and the strip."""
    win = lead_strip.window() or getattr(context, "window", None)
    if win is None:
        return
    for ar in win.screen.areas:
        ar.tag_redraw()


# ---------------------------------------------------------------------------
# the drag (no Blender event needed: ``Drag`` holds the logic, the operator feeds it the mouse – tests drive it too)
# ---------------------------------------------------------------------------

class Drag:
    """One drag in the strip: of a bar (``part`` BODY / START / END, ``index`` = its row), a stop (STOP, ``index`` =
    the stop) or the ruler (RULER: the slider). ``move(x, shift)`` sets the rows (the model follows), ``cancel`` puts
    it back."""

    def __init__(self, scene, lm, lay, x: float, part: str, index: int):
        self.scene, self.name, self.lay, self.x0, self.part, self.index = scene, lm.name, lay, float(x), part, index
        self.ppp = lay.px_per_pct()
        if part == S.RULER:
            self.before = float(lm.position)
            self.points = []
        elif part == S.STOP:
            self.before = float(lm.stops[index].at)
            self.points = S.snap_points(lead_strip.bars_of(scene, lm), -1)
        else:
            r = lm.rows[index]
            self.before = (float(r.start), float(r.end))
            self.points = S.snap_points(lead_strip.bars_of(scene, lm), index, [s.at for s in lm.stops])

    def lm(self):
        return self.scene.fresing.lead_motions.get(self.name)

    def start(self) -> None:
        """The press: the ruler jumps the slider to the mouse; a bar's row is selected."""
        lm = self.lm()
        if self.part == S.RULER:
            self.move(self.x0)
        elif self.part != S.STOP and lm is not None and lm.rows_index != self.index:
            lm.rows_index = self.index

    def move(self, x: float, shift: bool = False) -> str:
        """The mouse at ``x`` (region px): the new place; returns the hint line's words."""
        lm = self.lm()
        if lm is None:
            return ""
        if self.part == S.RULER:
            p = min(max(round(self.lay.pct_of(x), 1), 0.0), 100.0)
            if abs(lm.position - p) > 1e-6:
                lm.position = p                                      # (its update moves the model)
            return f"{lm.name}: {lm.position:.0f} %"
        d = (float(x) - self.x0) / max(1e-6, self.ppp)
        if self.part == S.STOP:
            if not 0 <= self.index < len(lm.stops):
                return ""
            st = lm.stops[self.index]
            at = S.stop_dragged(self.before, d, shift, self.points, self.ppp, self.lay.scale)
            if abs(st.at - at) > 1e-6:
                st.at = at
            return f"Stop “{st.name}” at {at:.0f} %"
        s, e = S.dragged(*self.before, self.part, d, shift, self.points, self.ppp, self.lay.scale)
        self.set(s, e)
        return f"{s:.0f}–{e:.0f} % of the slider"

    def set(self, s: float, e: float) -> None:
        lm = self.lm()
        if lm is None or not 0 <= self.index < len(lm.rows):
            return
        r = lm.rows[self.index]
        if abs(r.start - s) < 1e-6 and abs(r.end - e) < 1e-6:
            return
        # the raw values: Starts at / Ends at have an update callback, and each such set makes Blender evaluate the
        # whole scene (CLAUDE.md 8)
        r["start"], r["end"] = float(s), float(e)
        # the model follows once per move – by the lead motion we hold: row_changed's owner_of (path_from_id) searches
        # the whole file, 84 ms a call there
        lead_motions.apply(self.scene, lm)

    def cancel(self) -> None:
        lm = self.lm()
        if lm is None:
            return
        if self.part == S.RULER:
            lm.position = self.before
        elif self.part == S.STOP:
            if 0 <= self.index < len(lm.stops):
                lm.stops[self.index].at = self.before
        else:
            self.set(*self.before)


def busy_of(part: str, index: int):
    """What the strip draws as "being dragged": a row's index, ("stop", k) or -1 (the ruler)."""
    return ("stop", index) if part == S.STOP else (-1 if part == S.RULER else index)


class FRESING_OT_lead_bar_drag(bpy.types.Operator):
    """Drag a bar to move when its row runs on the slider, drag its ends to change where it starts and ends, drag a
    stop's tick to move the stop, or drag the ruler to try the slider. Shift snaps to other bars, stops and quarters.
    Esc puts it back"""

    bl_idname = "fresing.lead_bar_drag"
    bl_label = "Move a bar"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return lead_strip.is_strip(context) and _lm(context) is not None

    def invoke(self, context, event):
        region = context.region
        if region is None or region.type != "WINDOW":
            return {"PASS_THROUGH"}
        sc = context.scene
        lm = _lm(context)
        lay = lead_strip.layout_of(region, sc, lm)
        x, y = event.mouse_region_x, event.mouse_region_y
        h = S.hit(lay, x, y)
        if h is None:
            return {"CANCELLED"}
        p, part = h
        index = p if part == S.STOP else (-1 if part == S.RULER else p.bar.index)
        t0 = time.perf_counter()
        self._drag = Drag(sc, lm, lay, x, part, index)
        self._drag.start()
        lead_strip.STATE.update(busy=busy_of(part, index), said="", refused="")
        lead_strip.STATE["drag_ms"] = [(time.perf_counter() - t0) * 1000.0]
        context.window_manager.modal_handler_add(self)
        _redraw_window(context)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type == "MOUSEMOVE":
            t0 = time.perf_counter()
            lead_strip.STATE["said"] = self._drag.move(event.mouse_region_x, event.shift)
            lead_strip.STATE.setdefault("drag_ms", []).append((time.perf_counter() - t0) * 1000.0)
            context.area.tag_redraw()
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self._clear(context)
            return {"FINISHED"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._drag.cancel()
            self._clear(context)
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _clear(self, context) -> None:
        lead_strip.STATE.update(busy=None, said="")
        _redraw_window(context)


class FRESING_OT_lead_bar_hover(bpy.types.Operator):
    """Shows a bar's words while the mouse is over it"""

    bl_idname = "fresing.lead_bar_hover"
    bl_label = "Bar under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return lead_strip.STATE["busy"] is None and lead_strip.is_strip(context)

    def invoke(self, context, event):
        region = context.region
        lm = _lm(context)
        new = None
        if region is not None and region.type == "WINDOW" and lm is not None:
            lay = lead_strip.layout_of(region, context.scene, lm)
            h = S.hit(lay, event.mouse_region_x, event.mouse_region_y)
            if h is not None:
                p, part = h
                new = (p if part == S.STOP else (None if part == S.RULER else p.bar.index), part)
        st = lead_strip.STATE
        old = (st["hover"], st["part"])
        if new != old and not (new is None and old == (None, None)):
            st["hover"], st["part"] = new if new is not None else (None, None)
            context.window.cursor_set({S.BODY: "HAND", S.START: "MOVE_X", S.END: "MOVE_X", S.STOP: "MOVE_X",
                                       S.RULER: "SCROLL_X"}.get(st["part"], "DEFAULT"))
            context.area.tag_redraw()
        return {"PASS_THROUGH"}


# ---------------------------------------------------------------------------
# the window's buttons (core maths of 0572a; rows written with lead_motions.set_rows; one undo each)
# ---------------------------------------------------------------------------

def _usable(windows) -> list:
    """Every bar at least ``MIN_W`` wide (a lead motion that moves nothing takes 0 s at its own pace), inside 0–100 %."""
    out = []
    for a, b in windows:
        if b - a < S.MIN_W:
            a = min(a, 100.0 - S.MIN_W)
            b = a + S.MIN_W
        out.append((round(a, 3), round(b, 3)))
    return out


def _windows_to_rows(scene, lm, windows) -> None:
    c = lead_motions.to_core(lm)
    core.set_windows(c, windows)
    lead_motions.set_rows(lm, c.rows)
    lead_motions.apply(scene, lm)


def edit_values(context=None) -> dict:
    """The edit window's own choices (its operator's properties, kept on the window manager while it is open, never
    in the project): each at its own pace, the pause's size, the lead motion Add puts on."""
    from . import form_window
    d = form_window.data("fresing.lead_edit", context)
    return {"pace": bool(getattr(d, "pace", True)), "pause": float(getattr(d, "pause", 10.0)),
            "child": str(getattr(d, "child", ""))}


class FRESING_OT_lead_bars(bpy.types.Operator):
    """Lays the bars out again: All at once (every bar 0–100 %), One after another (end to end in the list's order,
    each as long as it takes at its own pace when that is ticked), Add pause after the picked bar, Put it after (the
    later of two bars that move one joint starts where the other ends), Stops at the bar ends"""

    bl_idname = "fresing.lead_bars"
    bl_label = "Lay the bars out"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    do: bpy.props.EnumProperty(items=(("ALL", "All at once", "Every bar runs over the whole slider, 0–100 %"),
                                      ("SEQ", "One after another", "The bars end to end in the list's order"),
                                      ("PAUSE", "Add pause after", "A gap where nothing moves after the picked bar"),
                                      ("AFTER", "Put it after", "The later bar starts where the other one ends"),
                                      ("STOPS", "Stops at the bar ends", "A named stop where each bar ends")),
                               name="Do", options={"SKIP_SAVE"})
    pace: bpy.props.BoolProperty(name="Each at its own pace", default=True, options={"SKIP_SAVE"},
                                 description="One after another: each bar as long as its lead motion takes at its "
                                             "own Seconds for ▶ (off: equal bars)")
    size: bpy.props.FloatProperty(name="Pause", default=10.0, min=1.0, max=50.0, options={"SKIP_SAVE"},
                                  description="How long the pause is, in % of the slider")
    i: bpy.props.IntProperty(default=-1, options={"SKIP_SAVE", "HIDDEN"})
    j: bpy.props.IntProperty(default=-1, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        lm = _lm(context)
        if lm is None or not len(lm.rows):
            cls.poll_message_set("Give the lead motion rows first (Add, or a joint)")
            return False
        return True

    def execute(self, context):
        sc = context.scene
        lm = _lm(context)
        c = lead_motions.to_core(lm)
        if self.do == "ALL":
            w = core.all_at_once(c)
        elif self.do == "SEQ":
            w = _usable(core.one_after_another(c, lead_motions.lib_of(sc), by_time=self.pace,
                                               overlap=sc.fresing.lead_overlap))
        elif self.do == "PAUSE":
            if not 0 <= lm.rows_index < len(lm.rows):
                self.report({"WARNING"}, "Pick the bar the pause comes after (click it in the strip or the list)")
                return {"CANCELLED"}
            w = core.add_pause(c, lm.rows_index, self.size)
        elif self.do == "AFTER":
            if not (0 <= self.i < len(lm.rows) and 0 <= self.j < len(lm.rows)):
                return {"CANCELLED"}
            w = core.put_after(c, self.i, self.j)
            a, b = w[self.j]
            if b - a < S.MIN_W:          # the earlier bar ends at 100 %: it gives up room for the later one
                s0, e0 = w[self.i]
                width = max(S.MIN_W, float(lm.rows[self.j].end) - float(lm.rows[self.j].start))
                cut = round(max(s0 + S.MIN_W, 100.0 - width), 3)
                w[self.i], w[self.j] = (s0, cut), (cut, round(min(100.0, cut + width), 3))
        else:
            # the bar ends' stops, and every stop of the user's own that is not at a bar's end (a mark kept)
            new = core.stops_at_bar_ends(c)
            names = {st.name for st in new}
            kept = [core.Stop(st.name, float(st.at)) for st in lm.stops
                    if st.name not in names and all(abs(float(st.at) - n.at) > 0.05 for n in new)]
            lead_motions.set_stops(lm, sorted(new + kept, key=lambda st: st.at))
            lead_strip.redraw()
            return {"FINISHED"}
        _windows_to_rows(sc, lm, w)
        return {"FINISHED"}


class FRESING_OT_lead_add_child(bpy.types.Operator):
    """Adds a bar that runs another lead motion, all of it, over the whole slider. A lead motion that would end up
    running itself, or would make more than 4 inside each other, is refused – the window says why"""

    bl_idname = "fresing.lead_add_child"
    bl_label = "Add"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    child: bpy.props.StringProperty(name="Lead motion", options={"SKIP_SAVE"},
                                    description="The lead motion this bar runs")

    @classmethod
    def poll(cls, context):
        return _lm(context) is not None

    def execute(self, context):
        lead_strip.warnings(context.scene, _lm(context))   # (worked out now, so the refusal below stays said)
        if not self.child:
            lead_strip.say(_lm(context), "Pick the lead motion to add first (the field left of Add).")
            self.report({"WARNING"}, lead_strip.STATE["refused"])
            return {"CANCELLED"}
        try:
            lead_motions.add_child_row(context.scene, _lm(context), self.child)
        except RuntimeError as exc:
            lead_strip.say(_lm(context), str(exc))
            self.report({"WARNING"}, str(exc))
            _redraw_window(context)
            return {"CANCELLED"}
        lead_strip.say(None, "")
        return {"FINISHED"}


class FRESING_OT_lead_row_pick(bpy.types.Operator):
    """Adds this joint as a row of the lead motion: from where it is now to its upper limit. Change its values and
    its part of the slider below"""

    bl_idname = "fresing.lead_row_pick"
    bl_label = "Add joint"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    joint: bpy.props.StringProperty(name="Joint", options={"SKIP_SAVE"}, description="The joint this row moves")

    @classmethod
    def poll(cls, context):
        return len(context.scene.fresing.joints) > 0

    def execute(self, context):
        sc = context.scene
        lm = lead_motions.active(sc) or lead_motions.add(sc)
        try:
            lead_motions.add_row(sc, lm, self.joint)
        except RuntimeError as exc:
            lead_strip.say(lm, str(exc))
            self.report({"WARNING"}, str(exc))
            _redraw_window(context)
            return {"CANCELLED"}
        lead_strip.say(None, "")
        _redraw_window(context)
        return {"FINISHED"}


class FRESING_OT_lead_way_back(bpy.types.Operator):
    """Makes the way back: a new lead motion whose 0 % is this one at 100 % – at first the same way reversed, so you
    can then reorder its bars (outriggers in last, for example). It is a second slider, not a step of the film: for the
    film's way back use And back again, in the Lead motions menu and in a Lead motion step"""

    bl_idname = "fresing.lead_way_back"
    bl_label = "Make the way back"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        lm = _lm(context)
        if lm is None or not len(lm.rows):
            cls.poll_message_set("Give the lead motion rows first")
            return False
        return True

    def execute(self, context):
        sc = context.scene
        lm = _lm(context)
        back = core.way_back(lead_motions.to_core(lm))
        new = lead_motions.add(sc, back.name, back.rows, seconds=back.seconds, description=lm.description)
        lead_motions.set_stops(new, back.stops)
        new.in_menu = lm.in_menu
        self.report({"INFO"}, f"Made “{new.name}”: the same way reversed – reorder its bars as you like")
        return {"FINISHED"}


ASK_REPLACE = "Replace its {n}? Record bars makes new bars from the sliders you drag."


class FRESING_OT_lead_record_bars(bpy.types.Operator):
    """Record bars: press it, then drag the sliders of the lead motions this one should run (Lead motions on the top
    bar, or Keep open) in the order and at the pace you want; Stop makes a bar of every stroke, pauses where you
    waited, and the Seconds for ▶ become the recording's length"""

    bl_idname = "fresing.lead_record_bars"
    bl_label = "Record bars"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    stop: bpy.props.BoolProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _lm(context) is not None

    def invoke(self, context, event):
        lm = _lm(context)
        if not self.stop and len(lm.rows) and not bpy.app.background:
            from ..core.words import plural
            return context.window_manager.invoke_confirm(
                self, event, title="Record bars", message=ASK_REPLACE.format(n=plural(len(lm.rows), "bar")),
                confirm_text="Record")
        return self.execute(context)

    def execute(self, context):
        sc = context.scene
        lm = _lm(context)
        if not self.stop:
            lead_strip.record_start(sc, lm)
            lead_strip.say(None, "")
            _redraw_window(context)
            # task 0695 (0667 lead 7): starting changes nothing in the project – no undo step (one Ctrl+Z did nothing
            # visible); Stop makes the bars and pushes the step
            return {"CANCELLED"}
        events, secs = lead_strip.record_stop()
        lib = lead_motions.all_core(sc)
        lib[lm.name] = lead_motions.to_core(lm)
        rows, left = [], []
        for r in core.from_recording(events, secs):
            ok, why = core.can_hold(lm.name, r.child, lib)
            (rows if ok else left).append(r if ok else why)
        _redraw_window(context)
        if not rows:
            lead_strip.say(lm, left[0] if left else "No slider was dragged while recording: nothing to make bars of.")
            self.report({"WARNING"}, lead_strip.STATE["refused"])
            return {"CANCELLED"}
        lead_motions.set_rows(lm, rows)
        lm.seconds = max(0.1, round(secs, 1))
        lead_motions.set_position(lm, 100.0, move=False)
        lead_strip.warnings(sc, lm)               # (the new rows' warnings first: they would clear what is said)
        lead_strip.say(lm, f"Left out: {left[0]}" if left else "")
        lead_strip.redraw()
        return {"FINISHED"}


class FRESING_OT_lead_use_pace(bpy.types.Operator):
    """Sets Seconds for ▶ to the time on the left: how long ▶ takes when no lead motion it runs moves faster than its own
    Seconds for ▶ would play it – each at its own pace"""

    bl_idname = "fresing.lead_use_pace"
    bl_label = "Use"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        lm = _lm(context)
        return lm is not None and any(lead_motions.is_child(r) for r in lm.rows)

    def execute(self, context):
        lm = _lm(context)
        lm.seconds = max(0.1, core.natural_seconds(lead_motions.to_core(lm), lead_motions.lib_of(context.scene)))
        return {"FINISHED"}


class FRESING_OT_lead_backwards(bpy.types.Operator):
    """Runs the picked bar's lead motion the other way: its From and To swap"""

    bl_idname = "fresing.lead_backwards"
    bl_label = "Backwards"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        lm = _lm(context)
        return lm is not None and 0 <= lm.rows_index < len(lm.rows) and lead_motions.is_child(lm.rows[lm.rows_index])

    def execute(self, context):
        lm = _lm(context)
        r = lm.rows[lm.rows_index]
        with lead_motions.quiet():
            r.child_from, r.child_to = float(r.child_to), float(r.child_from)
        lead_motions.row_changed(r)
        return {"FINISHED"}


class FRESING_OT_lead_stop_add(bpy.types.Operator):
    """Adds a named stop where the slider is now (Now): a place a Lead motion step can go to, and a chip in the
    drop-down"""

    bl_idname = "fresing.lead_stop_add"
    bl_label = "Add stop at Now"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return _lm(context) is not None

    def execute(self, context):
        lm = _lm(context)
        names = {s.name for s in lm.stops}
        n, k = "Stop", 1
        while n in names:
            k += 1
            n = f"Stop {k}"
        stops = [core.Stop(s.name, float(s.at)) for s in lm.stops] + [core.Stop(n, round(float(lm.position), 1))]
        lead_motions.set_stops(lm, sorted(stops, key=lambda s: s.at))
        lead_strip.redraw()
        return {"FINISHED"}


class FRESING_OT_lead_stop_remove(bpy.types.Operator):
    """Removes this stop (a Lead motion step that goes to it then shows it in red)"""

    bl_idname = "fresing.lead_stop_remove"
    bl_label = "Remove stop"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    index: bpy.props.IntProperty(default=-1, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        lm = _lm(context)
        return lm is not None and len(lm.stops) > 0

    def execute(self, context):
        lm = _lm(context)
        if not 0 <= self.index < len(lm.stops):
            return {"CANCELLED"}
        lm.stops.remove(self.index)
        lead_motions.settle_windows()          # task 0786: no button left pointing at a moved stop
        lead_strip.redraw()
        return {"FINISHED"}


class FRESING_OT_lead_warnings(bpy.types.Operator):
    """Every warning of this lead motion's bars"""

    bl_idname = "fresing.lead_warnings"
    bl_label = "All warnings"
    bl_options = {"INTERNAL"}

    @classmethod
    def description(cls, context, _props):
        lm = _lm(context)
        if lm is None:
            return cls.__doc__
        warn = lead_strip.warnings(context.scene, lm)
        return " · ".join(warn) if warn else "No warnings"

    def execute(self, context):
        lm = _lm(context)
        for w in (lead_strip.warnings(context.scene, lm) if lm is not None else []):
            self.report({"WARNING"}, w)
        return {"FINISHED"}


CLASSES = (FRESING_OT_lead_warnings, FRESING_OT_lead_bar_drag, FRESING_OT_lead_bar_hover, FRESING_OT_lead_bars, FRESING_OT_lead_add_child,
           FRESING_OT_lead_row_pick,
           FRESING_OT_lead_way_back, FRESING_OT_lead_record_bars, FRESING_OT_lead_use_pace, FRESING_OT_lead_backwards,
           FRESING_OT_lead_stop_add, FRESING_OT_lead_stop_remove)
_KEYMAPS: list = []


def register() -> None:
    """The strip's draw handler and its two keys (the classes are registered by ``registry``)."""
    lead_strip.register()
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Text", space_type="TEXT_EDITOR")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_lead_bar_drag.bl_idname, "LEFTMOUSE", "PRESS", head=True)))
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_lead_bar_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
    # Esc over the strip closes the window, as over its page (the Text editor has no "Frames" keymap, where the form
    # windows' own Esc sits); during a drag the drag takes it first (it puts the bar back)
    _KEYMAPS.append((km, km.keymap_items.new("fresing.form_key", "ESC", "PRESS", head=True)))


def unregister() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
    lead_strip.unregister()
