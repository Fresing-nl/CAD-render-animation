"""How a joint follows (task 0857b): the buttons of the curve in 4 Motion > Joints – by a ratio or by a curve, a ready
shape (cam, Geneva step, valve lift, sine), its points. ``ui_follow.py`` draws them, ``joints.set_curve`` does the work
(refused in words: the button reports it, nothing changes)."""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty

from ..core import follow_curve as FC
from . import joints

UNIT = {"ROTATE": "°", "SLIDE": " mm"}
_LIFT = {"ROTATE": 30.0, "SLIDE": 20.0}                 # a ready shape's first size
_FAR = {"ROTATE": 360.0, "SLIDE": 100.0}                # how far a new curve goes when the leader has no limits


def active(context):
    """(the joint picked in 4 Motion > Joints, its leader) when it follows one by a ratio or a curve, else (None, None)."""
    s = context.scene.fresing
    j = s.joints[s.joints_index] if 0 <= s.joints_index < len(s.joints) else None
    if j is None or not joints.is_valid(j) or not j.follows or j.couple_table:
        return None, None
    lead = joints.leader(context.scene, j)
    return (j, lead) if lead is not None else (None, None)


def order(j) -> list:
    """The indices of the points in the leader's order (the list shows them so)."""
    return sorted(range(len(j.curve)), key=lambda i: (j.curve[i].x, i))


def from_ratio(j, lead) -> list:
    """The points of a new curve: two, on the line its ratio gives now, over the leader's limits (none: a turn, or
    100 mm) – so the joint goes on as before until a point is moved."""
    lo, hi = 0.0, _FAR[lead.kind]
    if lead.use_limits and not joints.is_motor(lead):
        a, b = (joints.to_display(lead.kind, v) for v in joints.limits(lead))
        if b - a > 0.01:
            lo, hi = a, b
    k = joints.factor(lead.kind, j.kind, j.couple_ratio)
    at = [joints.to_display(j.kind, k * joints.from_display(lead.kind, x)) for x in (lo, hi)]
    return [(round(lo, 3), round(at[0], 3)), (round(hi, 3), round(at[1], 3))]


def _set(op, context, j, points, repeat, index=None) -> set:
    name = j.name
    try:
        joints.set_curve(context.scene, j, points, repeat)
    except RuntimeError as exc:
        op.report({"ERROR"}, str(exc))
        return {"CANCELLED"}
    j = joints.find(context.scene, name)
    j["_follow_error"] = ""
    if index is not None:
        j.curve_index = index
    context.scene.fresing.bounds_valid = False
    return {"FINISHED"}


class FRESING_OT_joint_by(bpy.types.Operator):
    """Follow by a ratio, or by a curve through your own points"""

    bl_idname = "fresing.joint_by"
    bl_label = "Ratio or curve"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(items=[("RATIO", "Ratio", ""), ("CURVE", "Curve", "")], default="RATIO")

    @classmethod
    def poll(cls, context):
        return active(context)[0] is not None

    @classmethod
    def description(cls, context, properties):
        if properties.mode == "CURVE":
            return ("This joint follows by a curve: you say where it stands for some positions of the other joint, and "
                    "it moves smoothly from one to the next (cams, valves, Geneva wheels, latches). It starts with the "
                    "ratio you have now: pick a ready shape, or change the points below")
        return ("This joint follows evenly, by one ratio (gears, telescope sections, wheels). The points of its curve "
                "are taken away (Ctrl+Z brings them back)")

    def execute(self, context):
        j, lead = active(context)
        if (self.mode == "CURVE") == bool(len(j.curve)):
            return {"FINISHED"}
        return _set(self, context, j, from_ratio(j, lead) if self.mode == "CURVE" else [], False, 0)


class FRESING_OT_curve_shape(bpy.types.Operator):
    """Fills the curve with a ready shape for one turn of the joint it follows: a cam with a rest, a Geneva step, a valve
    lift or a sine. A small window asks its size and where in the turn it moves; the points it makes are yours to change"""

    bl_idname = "fresing.curve_shape"
    fr_form = "window"
    bl_label = "Ready shape"
    bl_options = {"REGISTER", "UNDO"}

    shape: EnumProperty(name="Shape", items=FC.SHAPES, default="CAM", description="What the movement looks like over one turn")
    size: FloatProperty(name="Size", default=20.0, soft_min=-1000.0, soft_max=1000.0, precision=2, step=100,
                        description="How far this joint moves: mm when it slides, degrees when it turns. Negative: the "
                                    "other way. (A Geneva step: only which way round)")
    start: FloatProperty(name="Starts at", default=0.0, soft_min=-360.0, soft_max=360.0, precision=1, step=100,
                         description="The angle of the joint it follows, in degrees, where the movement begins")
    moving: FloatProperty(name="Way up takes", default=90.0, min=1.0, max=179.5, precision=1, step=100,
                          description="How many degrees of the turn the way up takes; the way down takes as many")
    rest: FloatProperty(name="Rests at the top", default=60.0, min=0.0, max=357.0, precision=1, step=100,
                        description="How many degrees of the turn the cam holds this joint at its highest place")
    slots: IntProperty(name="Slots", default=4, min=3, max=24,
                       description="The slots of the Geneva wheel: with 4 it turns 90° at every turn of the pin wheel")

    @classmethod
    def poll(cls, context):
        j, lead = active(context)
        if j is None:
            return False
        if lead.kind != "ROTATE":
            cls.poll_message_set("A ready shape is for one turn: the joint it follows slides. Type the points instead")
            return False
        return True

    def invoke(self, context, event):
        j, _lead = active(context)
        self.size = _LIFT[j.kind]
        from . import form_window
        return form_window.open(self, context, width=420, height=330, title="Ready shape", confirm="Use it",
                                icon="FCURVE")

    def draw(self, context):
        from . import ui
        layout = self.layout
        j, _lead = active(context)
        col = ui.split_props(layout)
        col.prop(self, "shape")
        ui.hint(layout, context, next(d for k, _n, d in FC.SHAPES if k == self.shape))
        col = ui.split_props(layout)
        if self.shape == "GENEVA":
            col.prop(self, "slots")
            col.prop(self, "start", text="Starts at (°)")
            if j is not None and j.kind != "ROTATE":
                ui.wrap(layout, context, f"A Geneva step turns a wheel, but '{j.name}' slides: pick another shape",
                        icon="ERROR", alert=True)
            return
        slides = j is not None and j.kind == "SLIDE"
        col.prop(self, "size", text="Moves (mm)" if slides else "Turns (°)")
        if self.shape != "SINE":
            col.prop(self, "moving", text="Way up takes (°)")
        if self.shape == "CAM":
            col.prop(self, "rest", text="Rests at the top (°)")
        col.prop(self, "start", text="Starts at (°)")

    def execute(self, context):
        j, _lead = active(context)
        if self.shape == "GENEVA" and j.kind != "ROTATE":
            self.report({"ERROR"}, f"A Geneva step turns a wheel, but '{j.name}' slides: pick another shape")
            return {"CANCELLED"}
        if self.shape == "CAM" and 2.0 * self.moving + self.rest > 359.0:
            self.report({"ERROR"}, f"The way up, the rest and the way down take {2.0 * self.moving + self.rest:.0f}°: "
                                   "more than one turn. Make one of them smaller")
            return {"CANCELLED"}
        pts = FC.shape(self.shape, self.size, self.start, self.moving, self.rest, self.slots)
        return _set(self, context, j, pts, True, 0)


class FRESING_OT_curve_point(bpy.types.Operator):
    """Add or remove a point of the curve"""

    bl_idname = "fresing.curve_point"
    bl_label = "Curve point"
    bl_options = {"REGISTER", "UNDO"}

    action: EnumProperty(items=[("ADD", "Add", ""), ("REMOVE", "Remove", "")], default="ADD")

    @classmethod
    def poll(cls, context):
        j, _lead = active(context)
        return j is not None and len(j.curve) > 0

    @classmethod
    def description(cls, context, properties):
        if properties.action == "REMOVE":
            return "Takes the picked point out of the curve (two points always stay)"
        return ("Adds a point halfway between the picked one and the next, on the curve as it is now; behind the last "
                "point: one step further. Then type where the two joints stand there")

    def execute(self, context):
        j, lead = active(context)
        pts, at = joints.curve_points(j), order(j)
        now = min(max(j.curve_index, 0), len(pts) - 1)
        if self.action == "REMOVE":
            if len(pts) <= 2:
                self.report({"WARNING"}, "A curve needs two points: change them, or pick By a ratio")
                return {"CANCELLED"}
            k = at.index(now)
            del pts[now]
            left = [i for i in at if i != now]
            to = left[min(k, len(left) - 1)]
            return _set(self, context, j, pts, j.curve_repeat, to - (to > now))
        k = at.index(now)
        x, y = pts[now]
        if k + 1 < len(at):
            nx = 0.5 * (x + pts[at[k + 1]][0])
        else:
            nx = x + (x - pts[at[k - 1]][0] if k else 0.25 * _FAR[lead.kind])
        if nx - x < 10.0 * FC.CLOSE:
            self.report({"WARNING"}, "There is no room between these two points: move one of them first")
            return {"CANCELLED"}
        turn = joints.round_of(j, lead)
        rep = bool(j.curve_repeat) and turn > FC.CLOSE
        if rep and lead.kind == "ROTATE" and nx > pts[at[0]][0] + turn - 0.01:
            self.report({"WARNING"}, "The curve is a whole turn long already: pick a point before the last one")
            return {"CANCELLED"}
        ny = float(FC.exact(pts, nx, rep, turn)) if k + 1 < len(at) or rep and lead.kind == "ROTATE" else y
        pts.append((round(nx, 3), round(ny, 3) if math.isfinite(ny) else y))
        return _set(self, context, j, pts, j.curve_repeat, len(pts) - 1)


CLASSES = (FRESING_OT_joint_by, FRESING_OT_curve_shape, FRESING_OT_curve_point)
