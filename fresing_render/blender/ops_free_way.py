"""Find the limits (task 0852j): the button in a joint's box, its Stop and its tick "Leave 5 mm". The work is in
``free_way.py``."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty

from ..core import joint_ways as W
from . import auto_joints, free_way, joints, longjob


def _active(context):
    s = context.scene.fresing if context.scene is not None else None
    return s.joints[s.joints_index] if s is not None and 0 <= s.joints_index < len(s.joints) else None


def _redraw(context) -> None:
    for win in getattr(context.window_manager, "windows", ()):
        for area in win.screen.areas:
            area.tag_redraw()


class FRESING_OT_free_way(bpy.types.Operator):
    """Works out from the shapes how far this joint goes each way until something touches, and sets that as its Min and Max.
    What rides on it goes along. The line below names the parts that meet"""

    bl_idname = "fresing.free_way"
    bl_label = "Find the limits"
    bl_options = {"REGISTER", "UNDO"}

    in_steps: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"})
    _timer = None

    @classmethod
    def poll(cls, context):
        if context.scene is None:
            return False
        why = free_way.check(context.scene, _active(context))
        if why or free_way.running():
            cls.poll_message_set(why or "Still looking at a joint")
            return False
        return True

    def invoke(self, context, event):
        self.in_steps = True
        return self.execute(context)

    def execute(self, context):
        scene, j = context.scene, _active(context)
        try:
            if not self.in_steps or context.window is None:
                free_way.find(scene, j)
                return self._set(scene, j)
            free_way.start(scene, j)
        except RuntimeError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self._timer = context.window_manager.event_timer_add(0.05, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _set(self, scene, j):
        said = free_way.apply(scene, j, auto_joints.gap())
        scene.fresing.last_message = said
        self.report({"INFO"}, said)
        return {"FINISHED"}

    def modal(self, context, event):
        if longjob.swallow_undo(self, context, event, "look at how far the joint goes"):
            return {"RUNNING_MODAL"}
        if event.type == "ESC" and event.value == "PRESS":
            free_way.stop()
            return {"RUNNING_MODAL"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        _redraw(context)
        if not free_way.ready():
            return {"PASS_THROUGH"}
        context.window_manager.event_timer_remove(self._timer)
        name, wrong = free_way.take()
        j = context.scene.fresing.joints.get(name)
        if wrong == "stopped":
            self.report({"INFO"}, "Stopped. The limits stay as they were")
        elif wrong:
            self.report({"ERROR"}, f"It did not work: {wrong}")
        elif j is None or not joints.is_valid(j):
            self.report({"WARNING"}, "The joint is gone: nothing was set")
        else:
            return self._set(context.scene, j)
        return {"CANCELLED"}


class FRESING_OT_free_way_stop(bpy.types.Operator):
    """Stops looking. The joint's limits stay as they are"""

    bl_idname = "fresing.free_way_stop"
    bl_label = "Stop"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        free_way.stop()
        return {"FINISHED"}


class FRESING_OT_free_way_option(bpy.types.Operator):
    """Leave 5 mm: the limits end 5 mm before the parts touch"""

    bl_idname = "fresing.free_way_option"
    bl_label = "Leave 5 mm"
    bl_options = {"INTERNAL"}

    what: bpy.props.StringProperty(default="leave", options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.what == "limits":
            return "Make gives every joint its Min and Max: how far it goes until something touches. Off: no limits are set"
        return ("The limits end 5 mm before the parts touch, so nothing rubs at the end of the way. Tick it before you press "
                "Find the limits, or Make the ticked")

    def execute(self, context):
        auto_joints.OPTIONS[self.what] = not auto_joints.OPTIONS[self.what]
        _redraw(context)
        return {"FINISHED"}


def tick(layout, what: str, text: str) -> None:
    layout.operator("fresing.free_way_option", text=text, depress=False, emboss=False,
                    icon="CHECKBOX_HLT" if auto_joints.OPTIONS[what] else "CHECKBOX_DEHLT").what = what


def draw(box, context, j) -> None:
    """The rows under a joint's Limits."""
    from .ui import hint
    scene = context.scene
    row = box.row(align=True)
    if free_way.running(j):
        row.progress(factor=free_way.progress(), text="Looking how far it goes")
        row.operator("fresing.free_way_stop", text="", icon="CANCEL")
    else:
        row.operator("fresing.free_way", icon="DRIVER_DISTANCE")
        sub = row.row(align=True)
        sub.alignment = "RIGHT"
        tick(sub, "leave", "Leave 5 mm")
    got = free_way.found(scene, j)
    if got is None:
        hint(box, context, "How far it goes until something touches, as its Min and Max", inset=12)
        return
    w, _at, left = got
    hint(box, context, w.text(auto_joints.gap()) + (f". {free_way.left_words(left)}" if left else ""), inset=12)


CLASSES = (FRESING_OT_free_way, FRESING_OT_free_way_stop, FRESING_OT_free_way_option)
assert W.GAP == 0.005                       # the texts say 5 mm
