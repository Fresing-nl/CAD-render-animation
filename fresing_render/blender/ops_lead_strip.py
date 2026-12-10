"""The edit window's strip: drag a bar, its ends, or the ruler (task 0572c).

**PREP PROTOTYPE (branch ``prep/0572c-edit-bars``, never merged).**

``fresing.lead_bar_drag`` sits first in the "Text" keymap (left mouse press); outside the lead motions window's strip
its poll is False and the press goes to Blender as before. A press on a bar selects its row (the page shows its
details) and drags it; on the ruler it drags the slider (the model follows, children too). The rows change while the
mouse moves – the model follows live through ``lead_motions.row_changed``, once per move – and the drag is ONE undo
step at the release. Esc / right mouse put the bar back.

``fresing.lead_bar_hover`` (mouse moves in "Text", passes every move on): the outline and the hover line.
"""

from __future__ import annotations

import bpy

from ..core import lead_strip as S
from . import lead_motions, lead_strip


class FRESING_OT_lead_bar_drag(bpy.types.Operator):
    """Drag a bar to move when its row runs on the slider, drag its ends to change where it starts and ends, or drag the
    ruler to try the slider. Shift: snaps to other bars, stops and quarters. Esc puts it back"""

    bl_idname = "fresing.lead_bar_drag"
    bl_label = "Move a bar"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return lead_strip.is_strip(context) and lead_motions.active(context.scene) is not None

    def invoke(self, context, event):
        region = context.region
        if region is None or region.type != "WINDOW":
            return {"PASS_THROUGH"}
        sc = context.scene
        lm = lead_motions.active(sc)
        lay = lead_strip.layout_of(region, sc, lm)
        x, y = event.mouse_region_x, event.mouse_region_y
        h = S.hit(lay, x, y)
        if h is None:
            return {"CANCELLED"}
        p, part = h
        self.lm_name, self.part, self.x0, self.ppp = lm.name, part, x, lay.px_per_pct()
        self.lay = lay
        if part == S.RULER:
            self.index = -1
            self.before = float(lm.position)
            lm.position = min(max(lay.pct_of(x), 0.0), 100.0)
        else:
            self.index = p.bar.index
            r = lm.rows[self.index]
            self.before = (float(r.start), float(r.end))
            self.points = S.snap_points(lead_strip.bars_of(sc, lm), self.index, [s.at for s in lm.stops])
            if lm.rows_index != self.index:
                lm.rows_index = self.index
        lead_strip.STATE.update(busy=self.index, said="")
        context.window_manager.modal_handler_add(self)
        context.area.tag_redraw()
        return {"RUNNING_MODAL"}

    def _row(self, context):
        lm = context.scene.fresing.lead_motions.get(self.lm_name)
        return lm, (lm.rows[self.index] if lm is not None and 0 <= self.index < len(lm.rows) else None)

    def _set(self, context, s, e) -> None:
        lm, r = self._row(context)
        if r is None or (abs(r.start - s) < 1e-6 and abs(r.end - e) < 1e-6):
            return
        with lead_motions.quiet():
            r.start, r.end = s, e
        lead_motions.row_changed(r)                  # the model follows once per move

    def modal(self, context, event):
        if event.type == "MOUSEMOVE":
            x = event.mouse_region_x
            if self.index < 0:
                lm = context.scene.fresing.lead_motions.get(self.lm_name)
                if lm is not None:
                    lm.position = min(max(self.lay.pct_of(x), 0.0), 100.0)
                    lead_strip.STATE["said"] = f"{lm.name}: {lm.position:.0f} %"
            else:
                d = (x - self.x0) / max(1e-6, self.ppp)
                s, e = S.dragged(*self.before, self.part, d, event.shift, self.points, self.ppp)
                self._set(context, s, e)
                lead_strip.STATE["said"] = f"{s:.0f}–{e:.0f} % of the slider"
            context.area.tag_redraw()
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self._clear(context)
            return {"FINISHED"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            if self.index < 0:
                lm = context.scene.fresing.lead_motions.get(self.lm_name)
                if lm is not None:
                    lm.position = self.before
            else:
                self._set(context, *self.before)
            self._clear(context)
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _clear(self, context) -> None:
        lead_strip.STATE.update(busy=None, said="")
        for ar in context.window.screen.areas:          # the page (row details, the warning line) and the strip
            ar.tag_redraw()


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
        lm = lead_motions.active(context.scene)
        new = None
        if region is not None and region.type == "WINDOW" and lm is not None:
            lay = lead_strip.layout_of(region, context.scene, lm)
            h = S.hit(lay, event.mouse_region_x, event.mouse_region_y)
            if h is not None and h[0] is not None:
                new = (h[0].bar.index, h[1])
            elif h is not None:
                new = (None, S.RULER)
        st = lead_strip.STATE
        old = (st["hover"], st["part"])
        if new != old and not (new is None and old == (None, None)):
            st["hover"], st["part"] = new if new is not None else (None, None)
            context.window.cursor_set({S.BODY: "HAND", S.START: "MOVE_X", S.END: "MOVE_X",
                                       S.RULER: "SCROLL_X"}.get(st["part"], "DEFAULT"))
            context.area.tag_redraw()
        return {"PASS_THROUGH"}


# ---------------------------------------------------------------------------
# the window's buttons (core maths of 0572a; rows written with lead_motions.set_rows / set_windows; one undo each)
# ---------------------------------------------------------------------------

def _lm(context):
    return lead_motions.active(context.scene)


def _windows_to_rows(scene, lm, windows) -> None:
    from ..core import lead_motions as core
    c = lead_motions.to_core(lm)
    core.set_windows(c, windows)
    lead_motions.set_rows(lm, c.rows)
    lead_motions.apply(scene, lm)


class FRESING_OT_lead_bars(bpy.types.Operator):
    """Lays the bars out again: All at once (every bar 0–100 %), One after another (end to end in the list's order,
    each as long as it takes at its own pace when that is ticked), Add pause after the picked bar, Put it after (the
    later of two bars that move one joint starts where the other ends), Stops at the bar ends"""

    bl_idname = "fresing.lead_bars"
    bl_label = "Lay the bars out"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    do: bpy.props.EnumProperty(items=(("ALL", "All at once", ""), ("SEQ", "One after another", ""),
                                      ("PAUSE", "Add pause after", ""), ("AFTER", "Put it after", ""),
                                      ("STOPS", "Stops at the bar ends", "")), options={"SKIP_SAVE"})
    pace: bpy.props.BoolProperty(default=True, options={"SKIP_SAVE"})
    size: bpy.props.FloatProperty(default=10.0, min=1.0, max=50.0, options={"SKIP_SAVE"})
    i: bpy.props.IntProperty(default=-1, options={"SKIP_SAVE"})
    j: bpy.props.IntProperty(default=-1, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        lm = _lm(context)
        return lm is not None and len(lm.rows) > 0

    def execute(self, context):
        from ..core import lead_motions as core
        sc = context.scene
        lm = _lm(context)
        c = lead_motions.to_core(lm)
        if self.do == "ALL":
            w = core.all_at_once(c)
        elif self.do == "SEQ":
            w = core.one_after_another(c, lead_motions.lib_of(sc), by_time=self.pace,
                                       overlap=sc.fresing.lead_overlap)
        elif self.do == "PAUSE":
            w = core.add_pause(c, lm.rows_index, self.size)
        elif self.do == "AFTER":
            if not (0 <= self.i < len(lm.rows) and 0 <= self.j < len(lm.rows)):
                return {"CANCELLED"}
            w = core.put_after(c, self.i, self.j)
        else:
            lead_motions.set_stops(lm, core.stops_at_bar_ends(c))
            return {"FINISHED"}
        _windows_to_rows(sc, lm, w)
        return {"FINISHED"}


class FRESING_OT_lead_add_child(bpy.types.Operator):
    """Adds a bar that runs another lead motion, all of it, over the whole slider. A lead motion that would end up
    running itself, or would make more than 4 inside each other, is refused – the window says why"""

    bl_idname = "fresing.lead_add_child"
    bl_label = "Add"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    child: bpy.props.StringProperty(options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return _lm(context) is not None

    def execute(self, context):
        try:
            lead_motions.add_child_row(context.scene, _lm(context), self.child)
        except RuntimeError as exc:
            lead_strip.STATE["refused"] = str(exc)
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        lead_strip.STATE["refused"] = ""
        return {"FINISHED"}


class FRESING_OT_lead_way_back(bpy.types.Operator):
    """Makes the way back: a new lead motion whose 0 % is this one at 100 % – at first the same way reversed, so you
    can then reorder its bars (outriggers in last, for example)"""

    bl_idname = "fresing.lead_way_back"
    bl_label = "Make the way back"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        lm = _lm(context)
        return lm is not None and len(lm.rows) > 0

    def execute(self, context):
        from ..core import lead_motions as core
        sc = context.scene
        lm = _lm(context)
        back = core.way_back(lead_motions.to_core(lm))
        new = lead_motions.add(sc, back.name, back.rows, seconds=back.seconds, description=lm.description)
        lead_motions.set_stops(new, back.stops)
        new.in_menu = lm.in_menu
        return {"FINISHED"}


class FRESING_OT_lead_record_bars(bpy.types.Operator):
    """Record bars: press Start, then drag the sliders of the lead motions this one should run (Lead motions on the
    top bar, or Keep open) in the order and at the pace you want; Stop makes a bar of every stroke, pauses where you
    waited"""

    bl_idname = "fresing.lead_record_bars"
    bl_label = "Record bars"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    stop: bpy.props.BoolProperty(options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return _lm(context) is not None

    def execute(self, context):
        import time
        from ..core import lead_motions as core
        sc = context.scene
        lm = _lm(context)
        rec = lead_strip.REC
        if not self.stop:
            rec.update(on=lm.name, t0=time.monotonic(), events=[])
            return {"FINISHED"}
        events, secs = rec["events"], time.monotonic() - rec["t0"]
        rec.update(on="", events=[])
        lib = lead_motions.all_core(sc)
        rows = [r for r in core.from_recording(events, secs) if core.can_hold(lm.name, r.child, lib)[0]]
        if not rows:
            self.report({"WARNING"}, "No slider was dragged while recording: nothing to make bars of")
            return {"CANCELLED"}
        lead_motions.set_rows(lm, rows)
        lead_motions.set_position(lm, 100.0, move=False)
        return {"FINISHED"}


CLASSES = (FRESING_OT_lead_bar_drag, FRESING_OT_lead_bar_hover, FRESING_OT_lead_bars, FRESING_OT_lead_add_child,
           FRESING_OT_lead_way_back, FRESING_OT_lead_record_bars)
_KEYMAPS: list = []


def register() -> None:
    for c in CLASSES:
        bpy.utils.register_class(c)
    lead_strip.register()
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Text", space_type="TEXT_EDITOR")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_lead_bar_drag.bl_idname, "LEFTMOUSE", "PRESS", head=True)))
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_lead_bar_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))


def unregister() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
    lead_strip.unregister()
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
