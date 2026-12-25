"""The buttons of the step "Ready-made move" (task 0854b; ``steps/camera_move.py`` draws them)."""

from __future__ import annotations

import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty

from ..core import camera_moves as cm
from . import animation, camera_moves, camera_path, steps


def _anim_and_step(context):
    from .ops_motion import _active_anim, _active_block
    return _active_anim(context), _active_block(context)


def _ready(context):
    """The picked step when it is a ready-made move, else None."""
    b = _anim_and_step(context)[1]
    return b if b is not None and b.kind == camera_moves.KIND else None


def _redraw(context) -> None:
    for area in (context.screen.areas if context.screen else ()):
        if area.type in ("VIEW_3D", "DOPESHEET_EDITOR"):
            area.tag_redraw()


class FRESING_OT_camera_ready_made(bpy.types.Operator):
    """Makes this camera step a ready-made move. It fits itself to the machine, whatever its size"""

    bl_idname = "fresing.camera_ready_made"
    bl_label = "Ready-made move"
    bl_options = {"REGISTER", "UNDO"}

    move: EnumProperty(name="Move", items=[(k.id, k.label, k.about + ".", n) for n, k in enumerate(cm.KINDS.values())])

    @classmethod
    def poll(cls, context):
        b = _anim_and_step(context)[1]
        return b is not None and bool(steps.camera_mode(b))

    @classmethod
    def description(cls, context, properties):
        return cm.KINDS[properties.move].about + ". It fits itself to the machine, whatever its size"

    def execute(self, context):
        a, b = _anim_and_step(context)
        if a is None or b is None or not steps.camera_mode(b):
            return {"CANCELLED"}
        camera_moves.choose(context.scene, a, b, self.move)
        animation.resolve_times(a)
        camera_path.tidy_paths(context.scene)            # (a Fly a path step's line goes with it)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_camera_plain(bpy.types.Operator):
    """Makes this step a camera step of your own again: Cut to, Move to, Orbit, Ride along, Fly a path or Watch part"""

    bl_idname = "fresing.camera_plain"
    bl_label = "Back to a plain Camera step"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _ready(context) is not None

    def execute(self, context):
        b = _ready(context)
        b.kind = "CAMERA"
        scene = context.scene
        if scene.fresing.anim_baked == _anim_and_step(context)[0].name:
            scene[animation.STALE] = True
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_camera_move_turn(bpy.types.Operator):
    """The camera goes this far round"""

    bl_idname = "fresing.camera_move_turn"
    bl_label = "Turn"
    bl_options = {"UNDO", "INTERNAL"}

    turn: FloatProperty(name="Turn", default=180.0, min=5.0, max=360.0)        # degrees

    @classmethod
    def poll(cls, context):
        return _ready(context) is not None

    def execute(self, context):
        _ready(context).mv_turn = math.radians(self.turn)
        return {"FINISHED"}


class FRESING_OT_camera_move_side(bpy.types.Operator):
    bl_idname = "fresing.camera_move_side"
    bl_label = "From this side"
    bl_options = {"UNDO", "INTERNAL"}

    own: BoolProperty(default=False, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return _ready(context) is not None

    @classmethod
    def description(cls, context, properties):
        if properties.own:
            return "Starts on the move's own side again"
        return "Starts on the side you look from now: turn the view to where the camera should start, then click"

    def execute(self, context):
        b = _ready(context)
        if self.own:
            b.mv_side_on = False
            return {"FINISHED"}
        pos = camera_path.view_point(context)
        if pos is None:
            self.report({"WARNING"}, "Open a 3D view first: the side is where it looks from")
            return {"CANCELLED"}
        camera_moves.side_from(context.scene, b, pos)
        return {"FINISHED"}


class FRESING_OT_camera_move_part(bpy.types.Operator):
    bl_idname = "fresing.camera_move_part"
    bl_label = "Use selected"
    bl_options = {"REGISTER", "UNDO"}

    clear: BoolProperty(default=False, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return _ready(context) is not None

    @classmethod
    def description(cls, context, properties):
        if properties.clear:
            return "Back to the whole model"
        return ("The camera goes round or towards the selected part or subassembly, and goes along when it moves. Click it "
                "in the view (or pick it in 2 Structure) first")

    def execute(self, context):
        from .ops_motion import _target_subassembly
        b = _ready(context)
        ob = None if self.clear else _target_subassembly(context)
        if ob is None and not self.clear:
            self.report({"WARNING"}, "Click a part of the machine first")
            return {"CANCELLED"}
        camera_moves.aim_at(context.scene, b, ob)
        return {"FINISHED"}


class FRESING_OT_camera_move_note(bpy.types.Operator):
    bl_idname = "fresing.camera_move_note"
    bl_label = "How it comes out"
    bl_options = {"INTERNAL"}

    note: StringProperty(options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return properties.note or "How the move comes out"

    def execute(self, context):
        self.report({"INFO"}, self.note)
        return {"FINISHED"}


class FRESING_MT_ready_made(bpy.types.Menu):
    """Ready-made camera moves that fit the machine by themselves"""

    bl_idname = "FRESING_MT_ready_made"
    bl_label = "Ready-made"

    def draw(self, context):
        layout = self.layout
        b = _anim_and_step(context)[1]
        now = b.mv_kind if b is not None and b.kind == camera_moves.KIND else ""
        for k in cm.KINDS.values():
            layout.operator("fresing.camera_ready_made", text=k.label, icon="CHECKMARK" if k.id == now else "BLANK1").move = k.id
        if now:
            layout.separator()
            layout.operator("fresing.camera_plain", icon="LOOP_BACK")


CLASSES = (FRESING_OT_camera_ready_made, FRESING_OT_camera_plain, FRESING_OT_camera_move_turn,
           FRESING_OT_camera_move_side, FRESING_OT_camera_move_part, FRESING_OT_camera_move_note, FRESING_MT_ready_made)
