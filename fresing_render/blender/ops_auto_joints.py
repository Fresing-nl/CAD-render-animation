"""Find joints… (task 0754): the button's operator (a function window, task 0282) and the buttons inside the window.
The work is in ``auto_joints.py``, the window's page in ``ui_auto_joints.py``. Only Make changes the project: one undo
step for everything it makes. Looking, ticking and showing leave no undo step and save nothing."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, StringProperty

from . import auto_joints, form_window


def _chosen(context) -> list:
    from .ops_motion import selected_movers
    return selected_movers(context)


def _may(cls, context) -> bool:
    from .ui_motion import can_edit_joints
    if context.scene is None or not can_edit_joints(context):
        return False
    if not any(True for _ in _first_part(context.scene)):
        cls.poll_message_set("Import a model first")
        return False
    return True


def _first_part(scene):
    from . import panel_cache
    return panel_cache.model_roots(scene)


class FRESING_OT_find_joints(bpy.types.Operator):
    """Looks at the parts' shapes for what can move: pins in holes, slides, cylinders, linkages. Shows them as arrows
    on the model and in a list. A tight fit or flat faces without a known guide wait for your tick. With parts selected it looks only at those. Nothing is made
    until you press Make"""

    bl_idname = "fresing.find_joints"
    bl_label = "Find joints…"
    bl_options = {"REGISTER", "UNDO"}
    fr_form = "window"

    @classmethod
    def poll(cls, context):
        return _may(cls, context)

    def invoke(self, context, event):
        if not (auto_joints.running() and form_window.is_open(self.bl_idname)):
            try:
                auto_joints.start(context.scene, _chosen(context))
            except RuntimeError as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
        return form_window.open(self, context, width=560, height=640, title="Find joints", confirm="Make the ticked",
                                icon="VIEWZOOM", min_width=380)

    def draw(self, context):
        from . import ui_auto_joints
        ui_auto_joints.draw(self.layout, context)

    def cancel(self, context):
        auto_joints.forget()

    def execute(self, context):
        scene = context.scene
        if auto_joints.running():
            self.report({"ERROR"}, "Still looking: wait for the list, or press Stop")
            return {"CANCELLED"}
        try:
            if auto_joints.finding() is None and bpy.app.background:      # a script: look, then make what is ticked
                auto_joints.look(scene, _chosen(context))
            res = auto_joints.make(scene)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        for rid, why in res["failed"]:
            self.report({"INFO"}, f"{rid} was not made: {why}")
        for note in res["notes"]:
            self.report({"INFO"}, note)
        if res["record"]:
            self.report({"INFO"}, f"No review record was written: {res['record']}")
        self.report({"WARNING" if res["failed"] else "INFO"}, auto_joints.says(res))
        auto_joints.forget()
        from . import panels
        panels.redraw()
        return {"FINISHED"}


class _Inside:
    """A button of the window: no undo step, nothing saved."""
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return True


class FRESING_OT_find_joints_look(_Inside, bpy.types.Operator):
    """Looks again, at the model as it is now. Joints you made meanwhile are not proposed again"""

    bl_idname = "fresing.find_joints_look"
    bl_label = "Look again"

    whole: BoolProperty(name="Whole model", description="Look at the whole model, not only at what is selected",
                        default=False, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.whole:
            return "Looks at the whole model. The ticks you set start again"
        return "Looks only at the parts selected in the 3D view and what touches them. The ticks you set start again"

    def execute(self, context):
        chosen = [] if self.whole else _chosen(context)
        if not self.whole and not chosen:
            self.report({"INFO"}, "Nothing is selected: click a part or a sub-assembly in the 3D view first")
            return {"CANCELLED"}
        try:
            auto_joints.start(context.scene, chosen)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_find_joints_stop(_Inside, bpy.types.Operator):
    """Stops looking. Nothing was changed; Look again starts over"""

    bl_idname = "fresing.find_joints_stop"
    bl_label = "Stop"

    def execute(self, context):
        auto_joints.stop()
        return {"FINISHED"}


class FRESING_OT_find_joints_tick(_Inside, bpy.types.Operator):
    """Ticks this row or takes the tick off. Only ticked rows are made. Of several answers for one place only one can
    be ticked"""

    bl_idname = "fresing.find_joints_tick"
    bl_label = "Tick"

    row: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        auto_joints.tick(self.row)
        return {"FINISHED"}


class FRESING_OT_find_joints_tick_all(_Inside, bpy.types.Operator):
    """Ticks every row but those one of your own joints already moves part of, or takes all ticks off"""

    bl_idname = "fresing.find_joints_tick_all"
    bl_label = "All"

    on: BoolProperty(name="Tick", description="Tick all rows (off: none)", default=True,
                     options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return ("Ticks every row, but not one that a joint of yours already moves part of" if properties.on
                else "Takes the tick off every row")

    def execute(self, context):
        auto_joints.tick_all(self.on)
        return {"FINISHED"}


class FRESING_OT_find_joints_show(_Inside, bpy.types.Operator):
    """Shows in the 3D view which parts this row is about, and draws its arrow thicker. Click again to end it"""

    bl_idname = "fresing.find_joints_show"
    bl_label = "Show its parts"

    row: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        (auto_joints.pick_loose if self.row.startswith("L") else auto_joints.pick)(context.scene, self.row)
        return {"FINISHED"}


class FRESING_OT_find_joints_page(_Inside, bpy.types.Operator):
    """Shows the next or the previous rows of a long list"""

    bl_idname = "fresing.find_joints_page"
    bl_label = "More rows"

    back: BoolProperty(name="Back", description="The rows before these", default=False,
                       options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import ui_auto_joints
        ui_auto_joints.turn(-1 if self.back else 1)
        auto_joints.redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_find_joints, FRESING_OT_find_joints_look, FRESING_OT_find_joints_stop,
           FRESING_OT_find_joints_tick, FRESING_OT_find_joints_tick_all, FRESING_OT_find_joints_show,
           FRESING_OT_find_joints_page)
