"""The button "Fit to the camera" in the sea's cut-away rows (5 Scene & Render > Background & surroundings, task
0532d). The work is in sea_cut.py."""

from __future__ import annotations

import bpy

from . import sea_cut


class FRESING_OT_sea_cut_fit(bpy.types.Operator):
    """Makes the cut-away behind the stern wider and longer until the camera sees the hanging cable and its
    touch-down through it. Uses the scene's camera – over the whole animation once it is built. Build does this by
    itself while 'Keep the touch-down in view' is on"""

    bl_idname = "fresing.sea_cut_fit"
    bl_label = "Fit to the camera"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        return scene is not None and sea_cut.box_cable(scene) is not None

    def execute(self, context):
        scene = context.scene
        if scene.camera is None:
            self.report({"WARNING"}, "Pick a camera first: the cut-away is fitted to what the camera sees")
            return {"CANCELLED"}
        got = sea_cut.fit_now(scene)
        if got.get("state") != "fitted":
            self.report({"WARNING"}, "The cable into the sea has no shape yet: set its touch-down first")
            return {"CANCELLED"}
        if got.get("changed"):
            sea_cut.redraw(scene)
        if got.get("capped"):
            self.report({"WARNING"}, sea_cut.LOW)
        elif not scene.fresing.sea_cut_camera:
            self.report({"INFO"}, "Fitted – it shows once 'Keep the touch-down in view' is ticked")
        else:
            self.report({"INFO"}, "The cut-away fits the camera: it sees the touch-down")
        return {"FINISHED"}


CLASSES = (FRESING_OT_sea_cut_fit,)
