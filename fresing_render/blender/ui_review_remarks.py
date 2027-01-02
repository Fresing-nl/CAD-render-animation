"""Film review controls. Limits belong to the user. Names and the folder last only this session."""
from __future__ import annotations

import time

import bpy
from bpy.props import BoolProperty, FloatProperty, StringProperty

from ..core import review_remarks as R
from ..core import review_store
from . import animation, longjob, review_notes, review_remarks, review_try, ui

PREFS = {}
for key, rule in R.RULES.items():
    PREFS["remark_on_" + key] = BoolProperty(
        name=rule.title, default=True, description="Check for this on the next pass. " + rule.advice)
    PREFS["remark_limit_" + key] = FloatProperty(
        name=rule.unit, min=.001, default=rule.limit, precision=3,
        description=f"Report {rule.title.lower()} {'below' if rule.below else 'at or above'} this value in {rule.unit}")
SESSION = {
    "fr_review_clients": StringProperty(name="Client names", options={"SKIP_SAVE"},
        description="Names to look for in the file's texts, separated by commas. Kept only in this session"),
    "fr_review_frames": StringProperty(name="Frame folder", subtype="DIR_PATH", options={"SKIP_SAVE"},
        description="Choose this film's folder of frame_0001.png pictures to check missing frames and exposure"),
}
JOB = {"running": False, "stop": False, "line": "", "scene": None}


def register_controls():
    for name, prop in SESSION.items():
        setattr(bpy.types.WindowManager, name, prop)


def unregister_controls():
    for name in SESSION:
        delattr(bpy.types.WindowManager, name)


def _settings():
    from . import prefs
    return prefs.get()


def _limits():
    p = _settings()
    if not p:
        return {}
    return {k: getattr(p, "remark_limit_" + k) if getattr(p, "remark_on_" + k) else None for k in R.RULES}


def controls(layout, context):
    wm = context.window_manager
    body = ui.fold(layout, "fr_film_rules", "Film checks", closed=True)
    if body is not None:
        body.prop(wm, "fr_review_frames")
        body.prop(wm, "fr_review_clients")
        p = _settings()
        if p:
            for k in R.RULES:
                row = body.row(align=True)
                row.prop(p, "remark_on_" + k)
                row.prop(p, "remark_limit_" + k)
    pending = review_try.read_try(context.scene)
    if pending and not pending.get("broken"):
        ui.wrap(layout, context, pending["words"])
        row = layout.row(align=True)
        row.operator("fresing.review_try_apply")
        row.operator("fresing.review_try_reset")
    if JOB["running"]:
        layout.operator("fresing.stop_film_check", icon="CANCEL")
    else:
        layout.operator("fresing.film_remarks", icon="VIEWZOOM")
    if JOB["scene"] == context.scene.session_uid and JOB["line"]:
        ui.wrap(layout, context, JOB["line"])
    else:
        layout.label(text="Esc stops the check" if JOB["running"] else "Checks stay on this PC")


def detail(box, scene, n):
    key = n["source"].removeprefix("app:")
    if key not in R.RULES:
        return
    if key == "jerk" and not review_try.read_try(scene):
        if animation.has_keys(scene):
            box.label(text="Stop the built film to try the fix")
        else:
            box.operator("fresing.film_fix").key = n["id"]
    if _settings():
        box.operator("fresing.film_silence").rule = key


class FRESING_OT_film_silence(bpy.types.Operator):
    """Switch off this check for all films on this PC. Switch it back on under Film checks"""
    bl_idname = "fresing.film_silence"
    bl_label = "Never say this"
    bl_options = {"INTERNAL"}

    rule: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        p = _settings()
        if not p or self.rule not in R.RULES:
            return {"CANCELLED"}
        setattr(p, "remark_on_" + self.rule, False)
        self.report({"INFO"}, R.RULES[self.rule].title + " switched off under Film checks")
        return {"FINISHED"}


class FRESING_OT_film_fix(bpy.types.Operator):
    """Try a smooth start and stop on the linked joint step. Apply keeps it and Reset puts it back"""
    bl_idname = "fresing.film_fix"
    bl_label = "Show the fix"
    bl_options = {"INTERNAL", "UNDO"}

    key: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        try:
            review_remarks.show_fix(context.scene, self.key)
        except (review_store.Refused, review_try.TryRefused, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Trying a smooth start and stop. Apply keeps it")
        return {"FINISHED"}


class FRESING_OT_stop_film_check(bpy.types.Operator):
    """Stop looking through the film and return to the original frame"""
    bl_idname = "fresing.stop_film_check"
    bl_label = "Stop film check"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        JOB["stop"] = True
        return {"FINISHED"}


class FRESING_OT_film_remarks(bpy.types.Operator):
    """Check the selected film on this PC. Adds up to twelve notes. Press Esc to stop"""
    bl_idname = "fresing.film_remarks"
    bl_label = "Look through my film"
    bl_options = {"INTERNAL", "UNDO"}

    @classmethod
    def poll(cls, context):
        return not JOB["running"] and context.scene is not None and animation.active(context.scene) is not None

    def execute(self, context):
        from . import ui_review_film as film
        film._stop(context)
        wm = context.window_manager
        JOB.update(scene=context.scene.session_uid, running=True, stop=False, line="Starting film check")
        self._scan = review_remarks.scan(context.scene, _limits(), wm.fr_review_clients, wm.fr_review_frames)
        self._timer = None
        if bpy.app.background:
            return self._advance(context, budget=None)
        self._timer = wm.event_timer_add(.02, window=context.window)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _advance(self, context, budget=.035):
        from . import ui_review_film as film
        start = time.monotonic()
        try:
            while budget is None or time.monotonic() - start < budget:
                JOB["line"] = next(self._scan)
        except StopIteration as finished:
            JOB["line"] = finished.value
            film.STATE.update(page=0, focus="film", filter=False, key="")
            self._finish(context)
            return {"FINISHED"}
        except Exception as exc:  # no abandoned timer or frame after a failed read
            JOB["line"] = f"Film check stopped. {exc}"
            self._finish(context)
            return {"CANCELLED"}
        film._redraw()
        return {"RUNNING_MODAL"}

    def _finish(self, context):
        from . import ui_review_film as film
        JOB["running"] = False
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        self._scan.close()
        film._redraw()

    def cancel(self, context):
        JOB["line"] = "Film check stopped"
        self._finish(context)

    def modal(self, context, event):
        if JOB["stop"] or event.type == "ESC" or context.scene.session_uid != JOB["scene"]:
            self.cancel(context)
            return {"CANCELLED"}
        if longjob.swallow_undo(self, context, event, "film check"):
            return {"RUNNING_MODAL"}
        if event.type == "TIMER":
            return self._advance(context)
        return {"PASS_THROUGH"}


CLASSES = (FRESING_OT_film_silence, FRESING_OT_film_fix, FRESING_OT_stop_film_check, FRESING_OT_film_remarks)
