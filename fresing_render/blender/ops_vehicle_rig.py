"""Buttons of "Set up a vehicle" and of 4 Motion > Vehicles on their wheels (task 0847a). The work: vehicle_rig.py; the
pages: ui_vehicle_rig.py. Every button also runs without a mouse (``"EXEC_DEFAULT"`` with ``names`` = object names in
place of what is clicked): the tour, the PC check and the tests use them so."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from ..core import vehicle_rig as V
from ..core.words import plural
from . import build, vehicle_rig as VR

SEP = ";"


def clicked(context, names: str = "") -> list:
    """The parts or sub-assemblies clicked in the main window, or those named."""
    if names:
        obs = [context.scene.objects.get(n.strip()) for n in names.split(SEP) if n.strip()]
        return [o for o in obs if o is not None]
    try:
        obs = [o for o in context.view_layer.objects if o.select_get()]
    except (AttributeError, RuntimeError):
        return []
    return [o for o in obs if o.get(build.PROP_KIND) in build.MODEL_KINDS]


def _redraw() -> None:
    from .ops_setup import redraw_all
    redraw_all()


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    names: StringProperty(default="", options={"SKIP_SAVE"},
                          description="Object names in place of the clicked parts, separated by ;")

    @classmethod
    def poll(cls, context):
        scene = context.scene
        return scene is not None and hasattr(scene, "fresing") and scene.fresing.model_count > 0

    def execute(self, context):
        try:
            text = self.work(context, context.scene, VR.active(context.scene))
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
        _redraw()
        return {"FINISHED"}


class _OnRig(_Op):
    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        rig = VR.active(context.scene)
        if rig is None:
            cls.poll_message_set("Pick the vehicle first: step 1 of Set up a vehicle")
            return False
        return True


class FRESING_OT_vehicle_setup(bpy.types.Operator):
    """Opens the Set-up window on Set up a vehicle: a car, a truck or a trailer on its wheels, one step at a time – the
    wheels are found, you say which axles steer and pick the suspension"""

    bl_idname = "fresing.vehicle_setup"
    bl_label = "Set up a vehicle"
    bl_options = set()

    new: BoolProperty(default=False, options={"SKIP_SAVE"}, description="Another vehicle, from step 1")

    @classmethod
    def poll(cls, context):
        return _Op.poll.__func__(cls, context)

    def execute(self, context):
        from . import ops_setup
        s = context.scene.fresing
        if self.new and VR.active(context.scene) is not None:
            s.vehicle_rigs_index = -1
        ops_setup.set_kind(context.scene, "VEHICLE")
        if self.new:
            ops_setup.go(context.scene, 0)
        if bpy.app.background:
            return {"FINISHED"}
        return bpy.ops.fresing.setup_window(kind="VEHICLE")


class FRESING_OT_vehicle_body(_Op, bpy.types.Operator):
    """Takes the vehicle the clicked part belongs to: the app finds its sub-assembly and looks for the wheels, the axles,
    the steering and the suspension"""

    bl_idname = "fresing.vehicle_body"
    bl_label = "Use clicked as the vehicle"

    def work(self, context, scene, _rig):
        rig = VR.pick_body(scene, clicked(context, self.names))
        return f"{rig.name}: {VR.look_like(rig)}"


class FRESING_OT_vehicle_level(_OnRig, bpy.types.Operator):
    """Takes the assembly one level above as the vehicle, or the biggest sub-assembly below, and looks for the wheels
    again"""

    bl_idname = "fresing.vehicle_level"
    bl_label = "One level up or down"

    up: BoolProperty(default=True, options={"SKIP_SAVE"}, description="Up (else down)")

    @classmethod
    def description(cls, context, properties):
        return ("Takes the assembly above as the vehicle and looks for the wheels again" if properties.up else
                "Takes the biggest sub-assembly below as the vehicle and looks for the wheels again")

    def work(self, context, scene, rig):
        VR.level(scene, rig, self.up)
        rig = VR.active(scene)
        return f"{rig.name}: {VR.look_like(rig)}"


class FRESING_OT_vehicle_turn(_OnRig, bpy.types.Operator):
    """The vehicle's front is at its other end: left and right change sides, and the axles are named from the new front.
    The model itself does not turn"""

    bl_idname = "fresing.vehicle_turn"
    bl_label = "The front is at the other end"

    def work(self, context, scene, rig):
        VR.turn_round(scene, rig)
        return "The front is at the other end now"


class FRESING_OT_vehicle_tick(_OnRig, bpy.types.Operator):
    """Ticked: this is one of the vehicle's wheels. Untick a round part that is no wheel, or a spare wheel; the axles are
    worked out again"""

    bl_idname = "fresing.vehicle_tick"
    bl_label = "This is a wheel"

    index: IntProperty(default=0, options={"SKIP_SAVE"}, description="Which one of the list")

    def work(self, context, scene, rig):
        VR.tick(scene, rig, self.index)
        return VR.look_like(rig)


class FRESING_OT_vehicle_wheel(_OnRig, bpy.types.Operator):
    """Adds the parts clicked in the main window as one wheel (Ctrl+click for more: tyre, rim, bolts). A wheel in the
    list that holds one of them is replaced"""

    bl_idname = "fresing.vehicle_wheel"
    bl_label = "Add clicked as a wheel"

    def work(self, context, scene, rig):
        VR.add_wheel(scene, rig, clicked(context, self.names))
        return VR.look_like(rig)


ROLE_WORDS = {"beam": "axle", "track_rod": "track rod", "steering_wheel": "steering wheel", "rack": "steering rack",
              "knuckle": "upright", "lower_arm": "lower arm", "upper_arm": "upper arm", "arm": "trailing arm",
              **dict(V.MORE_ROLES)}


class FRESING_OT_vehicle_use(_OnRig, bpy.types.Operator):
    """Takes the parts clicked in the main window for this place in the vehicle, or clears it"""

    bl_idname = "fresing.vehicle_use"
    bl_label = "Use clicked"

    axle: IntProperty(default=0, options={"SKIP_SAVE"}, description="Which axle, from the front")
    side: StringProperty(default="", options={"SKIP_SAVE"}, description="Which side: L, R or M")
    role: StringProperty(default="", options={"SKIP_SAVE"}, description="What the parts are")
    clear: BoolProperty(default=False, options={"SKIP_SAVE"}, description="Nothing is this")

    @classmethod
    def description(cls, context, properties):
        what = ROLE_WORDS.get(properties.role, "part")
        if properties.clear:
            return f"The vehicle has no {what} here: its parts go back to the body"
        return (f"Takes the parts you clicked in the main window (Ctrl+click for more) as the {what}. Its round holes and "
                "ends say how it moves")

    def work(self, context, scene, rig):
        if self.role not in ROLE_WORDS:
            raise RuntimeError(f"'{self.role}' is no part of a vehicle")
        axles = VR.draft(rig)["axles"]
        if self.role not in ("steering_wheel", "rack"):
            if not 0 <= self.axle < len(axles) or (self.role not in ("beam", "track_rod")
                                                   and self.side not in axles[self.axle]["sides"]):
                raise RuntimeError("That axle is no longer in the vehicle")
        if self.clear:
            VR.clear_part(scene, rig, self.axle, self.side, self.role)
            return ""
        VR.use_part(scene, rig, self.axle, self.side, self.role, clicked(context, self.names))
        return ""


class FRESING_OT_vehicle_show(bpy.types.Operator):
    """Selects these parts in the main window, so you see which ones they are"""

    bl_idname = "fresing.vehicle_show"
    bl_label = "Show in the view"
    bl_options = {"REGISTER"}

    parts: StringProperty(default="", options={"SKIP_SAVE"}, description="The parts' ids, separated by ;")

    @classmethod
    def poll(cls, context):
        return _Op.poll.__func__(cls, context) and VR.active(context.scene) is not None

    def execute(self, context):
        from .ops_flex import _select
        rig = VR.active(context.scene)
        want = set(self.parts.split(SEP)) if self.parts else V.all_parts(VR.draft(rig))
        obs = [o for o in VR.parts_below(rig.top, context.scene) if VR._uid(o) in want] if rig.top is not None else []
        n = _select(context, obs)
        if not n:
            self.report({"WARNING"}, "These parts are hidden or no longer in the model")
            return {"CANCELLED"}
        _redraw()
        return {"FINISHED"}


class FRESING_OT_vehicle_make(_OnRig, bpy.types.Operator):
    """Makes the vehicle's joints: every wheel rolls, the steered wheels turn with one Steer joint, the suspension moves
    each wheel up and down. Made before: they are made again, with their names and values. A built animation is taken
    off: press Build & play again"""

    bl_idname = "fresing.vehicle_make"
    bl_label = "Set it up"

    def work(self, context, scene, rig):
        had = VR.is_made(rig)
        rig = VR.set_up(scene, rig.top, rig=rig)
        n = len(VR.joints_of(scene, rig))
        said = "".join(f" – {w}" for w in VR.SAID)
        return f"{rig.name} is set up {'again ' if had else ''}with {plural(n, 'joint')}: try it{said}"


class FRESING_OT_vehicle_remove(_OnRig, bpy.types.Operator):
    """Takes this vehicle's set-up off: its wheel, steering and suspension joints go, its parts stay in the model. A
    wheel's joint you made yourself stays too"""

    bl_idname = "fresing.vehicle_remove"
    bl_label = "Remove set-up"

    def work(self, context, scene, rig):
        name = rig.name
        VR.back_to_start(scene, rig)
        VR.take_off(scene, rig)
        return f"The set-up of '{name}' was taken off"


class FRESING_OT_vehicle_start(_OnRig, bpy.types.Operator):
    """Puts the vehicle back where it stood before you drove it, its wheels straight and at their CAD height"""

    bl_idname = "fresing.vehicle_start"
    bl_label = "Back to start"

    def work(self, context, scene, rig):
        why = VR.why_not(scene, rig)
        if why:
            raise RuntimeError(why)
        VR.at_rest(scene, rig)
        return ""


def example(scene, top) -> object:
    """A vehicle set up from its shapes alone, as the buttons do (the tour, the PC check, the guide's pictures)."""
    rig = VR.pick_body(scene, [top], exact=True)
    return VR.set_up(scene, rig.top, rig=rig)


CLASSES = (FRESING_OT_vehicle_setup, FRESING_OT_vehicle_body, FRESING_OT_vehicle_level, FRESING_OT_vehicle_turn,
           FRESING_OT_vehicle_tick, FRESING_OT_vehicle_wheel, FRESING_OT_vehicle_use, FRESING_OT_vehicle_show,
           FRESING_OT_vehicle_make, FRESING_OT_vehicle_remove, FRESING_OT_vehicle_start)
