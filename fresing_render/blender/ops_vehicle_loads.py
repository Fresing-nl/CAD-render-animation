"""The buttons of 4 Motion > On a trailer (task 0884k). The work: vehicle_loads.py; the panel: ui_vehicle_loads.py."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, IntProperty, StringProperty

from . import vehicle_loads as VL


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    model: StringProperty(default="", options={"HIDDEN", "SKIP_SAVE"}, description="The model's object name in place of what is picked")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.mode == "OBJECT" and context.scene.fresing.model_count > 0

    def execute(self, context):
        scene = context.scene
        root = scene.objects.get(self.model) if self.model else VL.target(context)
        if root is None:
            self.report({"WARNING"}, "Click a part of the model you want on a trailer first")
            return {"CANCELLED"}
        try:
            text = self.work(scene, root, context)
        except VL.LoadError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        scene.fresing.last_message = text
        self.report({"INFO"}, text)
        for area in getattr(context.screen, "areas", []) if context.screen else []:
            area.tag_redraw()
        return {"FINISHED"}


class FRESING_OT_load_which(_Op, bpy.types.Operator):
    """Measures the picked model and looks for three trailers that can carry it, the most ordinary one first. Then press
    'Put it on this one' under the one you like"""

    bl_idname = "fresing.load_which"
    bl_label = "Which trailer?"
    bl_options = {"REGISTER"}

    def work(self, scene, root, context):
        got = VL.which(scene, root)
        if not got:
            raise VL.LoadError(VL.offers(scene, root)[3])
        return f"'{VL.name_of(root)}': {got[0].title} suits it best"


class FRESING_OT_load_put(_Op, bpy.types.Operator):
    """Puts this trailer under the model: the model stands on the bed with its weight over the axles and is tied down. It moves
    with the trailer from then on"""

    bl_idname = "fresing.load_put"
    bl_label = "Put it on this one"

    index: IntProperty(default=0, options={"HIDDEN", "SKIP_SAVE"}, description="Which of the trailers shown")

    def work(self, scene, root, context):
        got = VL.offers(scene, root)
        rows = got[2] if got else VL.which(scene, root)
        if not 0 <= self.index < len(rows):
            raise VL.LoadError("Press 'Which trailer?' first")
        return VL.put_on(scene, root, rows[self.index])


class FRESING_OT_load_put_picked(_Op, bpy.types.Operator):
    """Puts the model on the trailer you picked: click the model, then the trailer with Shift held down. The trailer stays where
    it is, the model goes to it"""

    bl_idname = "fresing.load_put_picked"
    bl_label = "Put it on the trailer I picked"

    trailer: StringProperty(default="", options={"HIDDEN", "SKIP_SAVE"}, description="The trailer's object name in place of what is picked")

    def work(self, scene, root, context):
        t = scene.objects.get(self.trailer) if self.trailer else VL.trailer_picked(context)
        if t is None or not VL.vehicles.is_vehicle(t):
            raise VL.LoadError("Click the model, then the trailer with Shift held down")
        return VL.put_on(scene, root, trailer=t)


class FRESING_OT_load_turn(_Op, bpy.types.Operator):
    """The model's other end points to the front of the trailer"""

    bl_idname = "fresing.load_turn"
    bl_label = "Turn it round"

    def work(self, scene, root, context):
        return VL.turn(scene, root)


class FRESING_OT_load_tie(_Op, bpy.types.Operator):
    """Ties the model down again with what you pick here. Also press it after you changed the model"""

    bl_idname = "fresing.load_tie"
    bl_label = "Tie it down with"

    how: EnumProperty(name="Tied down with", default="auto", items=[(i, t, "") for i, t in VL.HOWS], options={"SKIP_SAVE"},
                      description="What holds the model on the trailer")

    def work(self, scene, root, context):
        n = VL.tie(scene, root, self.how)
        return f"'{VL.name_of(root)}' is tied down" if n else f"'{VL.name_of(root)}' stands loose on the trailer"


class FRESING_OT_load_off(_Op, bpy.types.Operator):
    """Takes the model off the trailer: it goes back to where it stood. A trailer the app put under it goes too"""

    bl_idname = "fresing.load_off"
    bl_label = "Take it off the trailer"

    def work(self, scene, root, context):
        if VL.TEXT not in root:
            raise VL.LoadError(f"'{VL.name_of(root)}' stands on no trailer")
        return VL.take_off(scene, root)


CLASSES = (FRESING_OT_load_which, FRESING_OT_load_put, FRESING_OT_load_put_picked, FRESING_OT_load_turn, FRESING_OT_load_tie, FRESING_OT_load_off)
