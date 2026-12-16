"""Operators of the Toolbox inbox (task 0217): Bake now / Import now, Not now, and the status-bar line the inbox's
timer reports through. Task 0472: the popup of a job that just arrived (the side panel's box, in the middle of the
window)."""

from __future__ import annotations

import bpy
from bpy.props import StringProperty

from . import toolbox_inbox


class FRESING_OT_toolbox_start(bpy.types.Operator):
    """Starts the job another tool sent: a house from House Planner is imported into a scene of its own, baked with
    its own settings and sent back to House Planner by itself; your project does not change. Progress and Cancel show
    below while it runs"""

    bl_idname = "fresing.toolbox_start"
    bl_label = "Bake now"
    bl_options = {"REGISTER", "UNDO"}

    job: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        ib = toolbox_inbox.inbox()
        j = ib.jobs.get(properties.job) if ib else None
        if j is not None and j.action == "import-step":
            return ("Imports the STEP file another tool sent into this project, the same as File > Import > STEP. "
                    "A copy of the file is kept in Documents > Fresing Render > From the Toolbox")
        return cls.__doc__.replace("\n    ", " ")

    @classmethod
    def poll(cls, context):
        return toolbox_inbox.running() is None

    def execute(self, context):
        why = toolbox_inbox.start(context, self.job)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        toolbox_inbox.redraw()
        return {"FINISHED"}


class FRESING_OT_toolbox_not_now(bpy.types.Operator):
    """Turns the job down: the tool that sent it reads "You said not now in Fresing Render" and can send it again
    later. Nothing is imported"""

    bl_idname = "fresing.toolbox_not_now"
    fr_client_view = "a status-bar line; turning a job down (task 0217)"
    bl_label = "Not now"
    bl_options = {"REGISTER"}

    job: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        toolbox_inbox.not_now(self.job)
        toolbox_inbox.redraw()
        return {"FINISHED"}


class FRESING_OT_toolbox_cancel(bpy.types.Operator):
    """Stops the house bake for House Planner. Nothing is sent back; House Planner reads "Cancelled in Fresing
    Render". Your project does not change"""

    bl_idname = "fresing.toolbox_cancel"
    bl_label = "Cancel"

    def execute(self, context):
        toolbox_inbox.cancel()
        return {"FINISHED"}


def _gone_text(job: str) -> tuple:
    """What the popup says when its job is no longer waiting (task 0499, B9 row 21: after a good bake the popup kept
    saying "no longer waiting"): started, done, or turned down - in the words of what happened."""
    ib = toolbox_inbox.inbox()
    j = ib.jobs.get(job) if ib is not None else None
    state = getattr(j, "state", "")
    if state == "done":
        return "Done \u2013 sent back to House Planner", "CHECKMARK"
    if state == "working":
        return "Started \u2013 progress is in 5 Scene & Render > House from House Planner", "TIME"
    return "This job is no longer waiting", "INFO"


class FRESING_OT_toolbox_arrived(bpy.types.Operator):
    """Shows the job another tool just sent, in the middle of the window: Import now (or Bake now) starts it, Not now
    turns it down. Click elsewhere to close it: the job still waits in 5 Scene & Render"""

    bl_idname = "fresing.toolbox_arrived"
    fr_form = "popup"                 # task 0472: a job that just arrived – the side panel's box (Import now / Not now) in the middle of the window
    bl_label = "From Fresing ToolBox"
    bl_options = {"INTERNAL"}

    job: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        return context.window_manager.invoke_popup(self, width=toolbox_inbox.POPUP_WIDTH)

    def draw(self, context):
        from . import ui, ui_house
        j = next((j for j in toolbox_inbox.waiting() if j.id == self.job), None)
        if j is None:
            text, icon = _gone_text(self.job)
            self.layout.label(text=text, icon=icon)
            return
        with ui.popover_width(toolbox_inbox.POPUP_WIDTH // 20):
            ui_house.draw_job(self.layout, context, j)

    def execute(self, context):
        return {"FINISHED"}


class FRESING_OT_toolbox_report(bpy.types.Operator):
    """Shows a line about the Toolbox inbox in the status bar"""

    bl_idname = "fresing.toolbox_report"
    fr_client_view = "a status-bar line; turning a job down (task 0217)"
    bl_label = "Toolbox"
    bl_options = {"INTERNAL"}

    text: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        self.report({"INFO"}, self.text)
        return {"FINISHED"}


CLASSES = (FRESING_OT_toolbox_start, FRESING_OT_toolbox_not_now, FRESING_OT_toolbox_cancel, FRESING_OT_toolbox_arrived,
           FRESING_OT_toolbox_report)
