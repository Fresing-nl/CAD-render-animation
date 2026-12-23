"""The usual speeds beside a joint's Real speed (task 0856e, 4 Motion > Joints): a small menu of values that are common for
such a joint, each marked as a usual value – the machine's own data sheet counts."""

from __future__ import annotations

import bpy
from bpy.props import StringProperty

from . import joints
from ..core import real_speed as core
from ..core import units


def _joint(context):
    s = context.scene.fresing
    j = s.joints[s.joints_index] if 0 <= s.joints_index < len(s.joints) else None
    return j if j is not None and joints.is_valid(j) else None


def speed_text(kind: str, speed: float) -> str:
    """"2 °/s", "18 m/min" in the user's units (the unit the field beside it shows)."""
    f, word, _imp = units.field_unit(*(("turning", "°/s") if kind == "ROTATE" else ("speed", "m/min")))
    return f"{speed * f:.3g} {word}"


class FRESING_OT_usual_speed(bpy.types.Operator):
    """Puts a usual value in Real speed. It is a start: look up your machine's own speed in its data sheet"""
    bl_idname = "fresing.usual_speed"
    bl_label = "Usual speed"
    bl_options = {"UNDO", "INTERNAL"}

    usual: StringProperty(options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        return _joint(context) is not None

    @classmethod
    def description(cls, context, properties):
        if properties.usual == "none":
            return "No real speed: animation steps say nothing about this joint's speed"
        got = next((u for u in core.USUAL if u[0] == properties.usual), None)
        what = f"{got[4]}. " if got else ""
        return f"{what}A usual value to start with: look up your machine's own speed in its data sheet"

    def execute(self, context):
        j = _joint(context)
        got = next((u for u in core.USUAL if u[0] == self.usual), None)
        if self.usual != "none" and (got is None or got[2] != j.kind):
            self.report({"WARNING"}, "That speed is for another type of joint")
            return {"CANCELLED"}
        value = got[3] if got else 0.0
        if j.kind == "ROTATE":
            j.real_turn = value
        else:
            j.real_slide = value
        self.report({"INFO"}, f"'{j.name}': real speed {speed_text(j.kind, value)} (a usual value)" if got
                    else f"'{j.name}': no real speed")
        return {"FINISHED"}


class FRESING_MT_usual_speed(bpy.types.Menu):
    """Usual speeds to start with; your machine's data sheet counts"""
    bl_idname = "FRESING_MT_usual_speed"
    bl_label = "Usual speeds"

    def draw(self, context):
        layout = self.layout
        j = _joint(context)
        layout.label(text="Usual values – yours are in the machine's data sheet")
        layout.separator()
        if j is None:
            return
        for key, words, kind, speed, _what in core.USUAL:
            if kind == j.kind:
                layout.operator("fresing.usual_speed", text=f"{words}: {speed_text(kind, speed)}").usual = key
        layout.separator()
        layout.operator("fresing.usual_speed", text="Not known").usual = "none"


CLASSES = (FRESING_OT_usual_speed, FRESING_MT_usual_speed)
