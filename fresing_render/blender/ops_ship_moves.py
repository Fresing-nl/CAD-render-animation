"""Buttons of 4 Motion > Big ships (task 0890f). The work: ``ship_moves.py`` (what she does), ``ship_ways.py`` (ready moves)."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty

from . import drive as DR, ship_moves as S, ship_ways as W

WAYS = [("ON", "Float the load on", "She sinks until her deck is under water, tugs bring the load in, she rises, the water runs off and the load stands on its timber. "
                                    "Three steps you can change afterwards", 0),
        ("OFF", "Float the load off", "She sinks until the load floats, tugs take it away, she rises", 1),
        ("ROLL", "Roll on", "Her ramp folds down onto the quay and what you selected drives aboard, one behind the other: transporters, trucks, a row of cars. She sinks a "
                            "little under the weight and is brought level with ballast", 2),
        ("LEGS", "Legs down, hull up", "Her legs go down to the seabed and lift her hull out of the water", 3),
        ("GANGWAY", "Gangway out and back", "Her gangway reaches the spot picked below, holds its tip there while she moves on the waves, and comes back", 4),
        ("CRANES", "Cranes up", "Every crane raises its boom and turns out, one after the other", 5),
        ("HATCHES", "Hatches open", "Her hatch covers fold up or roll aside, one hatch after the other", 6),
        ("PIPE", "Dredge pipe over the side", "Her dredge pipe swings out and goes down to the seabed", 7)]
NEEDS = {"LEGS": "legs", "GANGWAY": "gangway", "CRANES": "crane", "HATCHES": "hatches", "PIPE": "pipe", "ROLL": "ramp"}


def _item(context):
    it = S.active(context.scene)
    return it if S.top_of(context.scene, it) is not None else None


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if _item(context) is None:
            cls.poll_message_set("Put a ship down first")
            return False
        return True

    def tried(self, fn):
        """Do it, or say in words why not."""
        try:
            return fn()
        except (ValueError, RuntimeError) as exc:
            self.report({"WARNING"}, str(exc))
            return None


class FRESING_OT_big_ship_add(_Op, bpy.types.Operator):
    """Puts a big ship on the water at the 3D cursor. She takes a load, moves her ramp or her cranes with the ready moves below"""

    bl_idname = "fresing.big_ship_add"
    bl_label = "Put a ship down"

    design: EnumProperty(name="Ship", items=[(i, t, d, k) for k, (i, t, d, _ok) in enumerate(W.SHIPS)], description="Which ship")

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT"

    def execute(self, context):
        it = self.tried(lambda: W.put(context, self.design))
        if it is None:
            return {"CANCELLED"}
        for o in context.selected_objects:
            o.select_set(False)
        it.top.select_set(True)
        context.view_layer.objects.active = it.top
        return {"FINISHED"}


class FRESING_OT_big_ship_take(_Op, bpy.types.Operator):
    """Takes the selected big ship into this list, so that she can do the ready moves. She stays where she is and looks the same"""

    bl_idname = "fresing.big_ship_take"
    bl_label = "Let the selected one do things"

    @classmethod
    def poll(cls, context):
        root = S.ship_root(context.active_object)
        if root is None or S.of(context.scene, root) is not None:
            cls.poll_message_set("Select a ship that is not in the list yet")
            return False
        return True

    def execute(self, context):
        root = S.ship_root(context.active_object)
        if not S.is_ship(root):
            self.report({"WARNING"}, "This is a small boat: only ships do these moves")
            return {"CANCELLED"}
        S.take(context.scene, root)
        return {"FINISHED"}


class FRESING_OT_big_ship_remove(_Op, bpy.types.Operator):
    """Takes this ship out of the scene with her tugs, their lines and the timber. Her load stays where it stands"""

    bl_idname = "fresing.big_ship_remove"
    bl_label = "Remove the ship"

    @classmethod
    def poll(cls, context):
        return S.active(context.scene) is not None

    def execute(self, context):
        DR.still(context.scene)
        W.remove(context.scene, S.active(context.scene))
        return {"FINISHED"}


class FRESING_OT_big_ship_load(_Op, bpy.types.Operator):
    """Makes the selected thing her load: a model, a prop or another ship. Stand it where it goes on her deck, or let it float beside her"""

    bl_idname = "fresing.big_ship_load"
    bl_label = "Make it her load"

    def execute(self, context):
        got = self.tried(lambda: W.set_load(context, _item(context)))
        if got is None:
            return {"CANCELLED"}
        self.report({"INFO"}, f"Her load: {DR.shown_name(got)}")
        return {"FINISHED"}


class FRESING_OT_big_ship_way(_Op, bpy.types.Operator):
    """Adds a ready move to the animation"""

    bl_idname = "fresing.big_ship_way"
    bl_label = "Ready move"

    what: EnumProperty(name="Move", items=WAYS, options={"SKIP_SAVE"}, description="Which ready move is added to the animation")

    @classmethod
    def description(cls, context, properties):
        return next(w[2] for w in WAYS if w[0] == properties.what)

    def execute(self, context):
        scene, it = context.scene, _item(context)
        fn = {"ON": lambda: W.float_on(scene, it), "OFF": lambda: W.float_off(scene, it), "ROLL": lambda: W.roll_on(context, it), "LEGS": lambda: W.legs_down(scene, it),
              "GANGWAY": lambda: W.gangway_out(scene, it), "CRANES": lambda: W.cranes_up(scene, it), "HATCHES": lambda: W.hatches_open(scene, it), "PIPE": lambda: W.pipe_out(scene, it)}[self.what]
        n = len(scene.fresing.animations)
        if self.tried(fn) is None:
            return {"CANCELLED"} if len(scene.fresing.animations) == n else {"FINISHED"}
        self.report({"INFO"}, f"Added to '{scene.fresing.animations[scene.fresing.animations_index].name}': press Build & play")
        return {"FINISHED"}


class FRESING_OT_big_ship_step(_Op, bpy.types.Operator):
    """Adds one Big ship step at the end of the animation. Choose in 6 Animation what she does in it"""

    bl_idname = "fresing.big_ship_step"
    bl_label = "Add a single step"

    def execute(self, context):
        it = _item(context)
        DR.still(context.scene)
        W.add_step(context.scene, it, "SINK", 10.0, down=0.0)
        self.report({"INFO"}, "Added a Big ship step: choose what she does in 6 Animation")
        return {"FINISHED"}


class FRESING_OT_big_ship_part(bpy.types.Operator):
    """Picks which of her parts this step moves"""

    bl_idname = "fresing.big_ship_part"
    bl_label = "Part"
    bl_options = {"REGISTER", "UNDO"}

    part: StringProperty(options={"SKIP_SAVE"}, description="The part")

    @classmethod
    def poll(cls, context):
        from . import animation
        a = animation.active(context.scene)
        return a is not None and 0 <= a.blocks_index < len(a.blocks) and a.blocks[a.blocks_index].kind == "SHIP"

    def execute(self, context):
        from . import animation
        a = animation.active(context.scene)
        a.blocks[a.blocks_index].ship_part = self.part
        return {"FINISHED"}


CLASSES = (FRESING_OT_big_ship_add, FRESING_OT_big_ship_take, FRESING_OT_big_ship_remove, FRESING_OT_big_ship_load, FRESING_OT_big_ship_way, FRESING_OT_big_ship_step, FRESING_OT_big_ship_part)
