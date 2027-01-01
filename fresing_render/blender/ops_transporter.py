"""Buttons of 4 Motion > Heavy transporters (task 0889c). The work: ``transporter.py`` (what it does), ``transporter_ways.py`` (ready ways)."""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty

from ..core import heavy_drive as H
from . import drive as DR, transporter as T, transporter_load as L, transporter_ways as W, vehicles as V

WAYS = [("UNDER", "Drive under, lift, drive away", "Drives under the load, lifts it off its stands and takes it 20 m ahead: two paths and the bed steps. Drag the paths' "
                                                    "points afterwards", 0),
        ("DOWN", "Set down and drive out", "Lowers the bed until the load stands on what is under it, and drives out ahead", 1),
        ("LEFT", "Round a corner to the left", "Ahead, round a corner of 90° to the left, ahead", 2),
        ("RIGHT", "Round a corner to the right", "Ahead, round a corner of 90° to the right, ahead", 3),
        ("SHIP", "Onto the ship", "Over the ramp onto the middle of the ship or barge picked below. The load stays level", 4)]


def _item(context):
    it = T.active(context.scene)
    return it if it is not None and T.top_of(context.scene, it) is not None else None


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if _item(context) is None:
            cls.poll_message_set("Put a transporter down first")
            return False
        return True

    def tried(self, fn):
        """Do it, or say in words why not."""
        try:
            return fn()
        except (ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return None


class FRESING_OT_transporter_add(_Op, bpy.types.Operator):
    """Puts a modular transporter at the 3D cursor: a bed on rows of wheel pairs that all steer. Change its lines and trains afterwards in the box at the lower left"""

    bl_idname = "fresing.transporter_add"
    bl_label = "Put a transporter down"

    lines: IntProperty(name="Lines", default=12, min=2, max=60, description="How many axle lines it has, one behind the other. A line carries about 30 to 40 tonnes")
    trains: EnumProperty(name="Side by side", default="one", items=[("one", "One train", "3 m wide", 0), ("two", "Two trains", "Two beside each other that act as one", 1),
                                                                    ("three", "Three trains", "Three beside each other that act as one", 2)], description="How many rows of modules drive beside each other as one transporter")
    gap: FloatProperty(name="Between them", default=1.9, min=.2, max=12.0, unit="LENGTH", description="The space between two trains side by side")

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT"

    def execute(self, context):
        it = self.tried(lambda: W.put(context, self.lines, self.trains, self.gap))
        if it is None:
            return {"CANCELLED"}
        for o in context.selected_objects:
            o.select_set(False)
        it.top.select_set(True)
        context.view_layer.objects.active = it.top
        return {"FINISHED"}


class FRESING_OT_transporter_let_drive(_Op, bpy.types.Operator):
    """Gives the selected modular transporter a bed that goes up and down and wheels that steer. It stays where it is and looks the same"""

    bl_idname = "fresing.transporter_let_drive"
    bl_label = "Let the selected one drive"

    @classmethod
    def poll(cls, context):
        root = V.of(context.active_object) if context.active_object is not None else None
        if not T.is_transporter(root) or T.of(context.scene, root) is not None:
            cls.poll_message_set("Select a modular transporter that does not drive yet")
            return False
        return True

    def execute(self, context):
        return {"FINISHED"} if self.tried(lambda: T.let_drive(context.scene, V.of(context.active_object))) is not None else {"CANCELLED"}


class FRESING_OT_transporter_remove(_Op, bpy.types.Operator):
    """Takes this transporter out of the scene with its paths. Its load stays where it stands; a model that Carry my model lifted goes back to where it was, its supports go too"""

    bl_idname = "fresing.transporter_remove"
    bl_label = "Remove the transporter"

    @classmethod
    def poll(cls, context):
        return T.active(context.scene) is not None

    def execute(self, context):
        DR.still(context.scene)
        T.remove(context.scene, T.active(context.scene))
        return {"FINISHED"}


class FRESING_OT_transporter_load(_Op, bpy.types.Operator):
    """Makes the selected things its load: a model, a prop, any object. A Bed step that takes the load lifts them; they ride along until they are set down"""

    bl_idname = "fresing.transporter_load"
    bl_label = "Add selected"

    def execute(self, context):
        n = W.add_loads(context.scene, _item(context), W.selected_loads(context))
        if not n:
            self.report({"WARNING"}, "Select the thing it should carry first (not a transporter)")
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_transporter_unload(_Op, bpy.types.Operator):
    """This thing is no longer its load. It stays where it stands"""

    bl_idname = "fresing.transporter_unload"
    bl_label = "Not its load"

    index: IntProperty(options={"HIDDEN", "SKIP_SAVE"})

    def execute(self, context):
        it = _item(context)
        if not 0 <= self.index < len(it.loads):
            return {"CANCELLED"}
        it.loads.remove(self.index)
        L.weigh(context.scene, it)
        return {"FINISHED"}


class FRESING_OT_transporter_way(_Op, bpy.types.Operator):
    """Adds a ready way to the animation"""

    bl_idname = "fresing.transporter_way"
    bl_label = "Ready way"

    what: EnumProperty(name="Way", items=WAYS, options={"SKIP_SAVE"}, description="Which ready way is added to the animation")

    @classmethod
    def description(cls, context, properties):
        return next(w[2] for w in WAYS if w[0] == properties.what)

    def execute(self, context):
        scene, it = context.scene, _item(context)
        DR.still(scene)
        fn = {"UNDER": lambda: W.under(scene, it), "DOWN": lambda: W.down(scene, it), "LEFT": lambda: W.corner(scene, it, 90.0), "RIGHT": lambda: W.corner(scene, it, -90.0),
              "SHIP": lambda: W.aboard(scene, it)}[self.what]
        n = len(scene.fresing.animations)

        def do():
            fn()
            return True
        if self.tried(do) is None:
            return {"CANCELLED"} if len(scene.fresing.animations) == n else {"FINISHED"}
        self.report({"INFO"}, f"Added to '{scene.fresing.animations[scene.fresing.animations_index].name}': press Build & play")
        return {"FINISHED"}


class FRESING_OT_transporter_bed(_Op, bpy.types.Operator):
    """Adds a Bed step at the end of the animation in 6 Animation: the bed goes to a height or leans, and takes or leaves the load"""

    bl_idname = "fresing.transporter_bed"
    bl_label = "Add a bed step"

    def execute(self, context):
        it = _item(context)
        W.bed(context.scene, it, it.height, long=it.lean_long, side=it.lean_side)
        self.report({"INFO"}, "Added a Bed step: set its height in 6 Animation")
        return {"FINISHED"}


class FRESING_OT_transporter_program(bpy.types.Operator):
    """How the transporter goes along this piece of the path. Its wheels turn over before it drives off"""

    bl_idname = "fresing.transporter_program"
    bl_label = "How it goes"
    bl_options = {"REGISTER", "UNDO"}

    program: EnumProperty(name="How it goes", items=[(k, v[0], v[1], i) for i, (k, v) in enumerate(H.PROGRAMS.items())], options={"SKIP_SAVE"}, description="How all lines steer along this piece")

    @classmethod
    def description(cls, context, properties):
        return H.PROGRAMS[properties.program][1]

    @classmethod
    def poll(cls, context):
        it = DR.active(context.scene)
        return it is not None and it.thing is not None and T.is_transporter(it.thing)

    def execute(self, context):
        it = DR.active(context.scene)
        try:
            W.set_program(context.scene, it, piece_of(it), self.program)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_transporter_spot(bpy.types.Operator):
    """At the end of the path it turns on the spot, round its own middle. Its wheels turn over first"""

    bl_idname = "fresing.transporter_spot"
    bl_label = "Turn on the spot at the end"
    bl_options = {"REGISTER", "UNDO"}

    angle: FloatProperty(name="Turn", default=math.pi / 2, min=-2 * math.pi, max=2 * math.pi, subtype="ANGLE", description="How far it turns: above 0 to the left")

    poll = FRESING_OT_transporter_program.poll

    def execute(self, context):
        try:
            W.spot(context.scene, DR.active(context.scene), math.degrees(self.angle))
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


def piece_of(item) -> int:
    """The piece of the picked dot, else the first one that is driven."""
    got = DR.picked(item)
    if got is not None:
        return int(got[1])
    return next((i for i, p in enumerate(DR.read(item).pieces) if p.kind == "drive"), 0)


CLASSES = (FRESING_OT_transporter_add, FRESING_OT_transporter_let_drive, FRESING_OT_transporter_remove, FRESING_OT_transporter_load, FRESING_OT_transporter_unload,
           FRESING_OT_transporter_way, FRESING_OT_transporter_bed, FRESING_OT_transporter_program, FRESING_OT_transporter_spot)
