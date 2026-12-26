"""The buttons of the step "Ready-made move" (task 0854b; ``steps/camera_move.py`` draws them)."""

from __future__ import annotations

import math
import os

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty

from ..core import camera_moves as cm
from . import animation, camera_moves, camera_path, key_states, steps

TILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "camera_tiles")
_ICONS: list = [None]             # the picture collection, made the first time the tiles are drawn


def tile(move: str) -> int:
    """The icon number of a move's picture (``data/camera_tiles``, drawn by ``tools/make_camera_tiles.py``); 0: none."""
    from bpy.utils import previews
    if _ICONS[0] is None:
        _ICONS[0] = previews.new()
    coll = _ICONS[0]
    if move not in coll:
        path = os.path.join(TILES, move + ".png")
        if not os.path.isfile(path):
            return 0
        coll.load(move, path, "IMAGE")
    return coll[move].icon_id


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
    far: BoolProperty(default=False, options={"SKIP_SAVE"})            # task 0854e: a Focus pull's second part

    @classmethod
    def poll(cls, context):
        return _ready(context) is not None

    @classmethod
    def description(cls, context, properties):
        b = _ready(context)
        if b is not None and b.mv_kind == "FOCUS_PULL":
            if properties.clear:
                return "Takes this part out: pick another one"
            return (f"The selected part is the one that is sharp {'at the end' if properties.far else 'first'}. The camera "
                    "looks for a place from where both are seen. Click the part in the view (or pick it in 2 Structure) "
                    "first")
        if properties.clear:
            return "Back to the whole model"
        if b is not None and b.mv_kind == "FOLLOW":
            return ("The camera goes along with the selected part or subassembly, a little late. Click it in the view (or "
                    "pick it in 2 Structure) first")
        return ("The camera goes round or towards the selected part or subassembly, and goes along when it moves. Click it "
                "in the view (or pick it in 2 Structure) first")

    def execute(self, context):
        from .ops_motion import _target_subassembly
        b = _ready(context)
        ob = None if self.clear else _target_subassembly(context)
        if ob is None and not self.clear:
            self.report({"WARNING"}, "Click a part of the machine first")
            return {"CANCELLED"}
        (camera_moves.far_at if self.far else camera_moves.aim_at)(context.scene, b, ob)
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


class FRESING_OT_camera_move_add(bpy.types.Operator):
    bl_idname = "fresing.camera_move_add"
    bl_label = "Add camera move"
    bl_options = {"REGISTER", "UNDO"}

    move: EnumProperty(name="Move", items=[(k.id, k.label, k.about + ".", n) for n, k in enumerate(cm.KINDS.values())])
    part: StringProperty(options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        about = cm.KINDS[properties.move].about
        if properties.part:
            how = {"ORBIT": "round", "FOLLOW": "along with"}.get(properties.move, "towards")
            return f"{about}: the camera goes {how} this part. " \
                   "Adds the step at the playhead"
        return about + ". It fits itself to the machine. Adds the step at the playhead"

    def execute(self, context):
        from .ops_motion import _active_anim
        scene = context.scene
        part = bpy.data.objects.get(self.part) if self.part else None
        if self.part and part is None:
            return {"CANCELLED"}
        a = _active_anim(context)
        made = a is None
        if made:
            bpy.ops.fresing.anim_add()
            a = _active_anim(context)
        t = max(0, scene.frame_current - 1) / animation.fps_of(a)
        res = key_states.drop(scene, a, key_states.camera_move(scene, a, self.move, part=part), t)
        if not res.ok:
            if made:
                scene.fresing.animations.remove(scene.fresing.animations_index)
            self.report({"WARNING"}, res.refused)
            return {"CANCELLED"}
        a.blocks_index = res.index
        animation.resolve_times(a)
        camera_path.tidy_paths(scene)
        camera_moves.rekey(scene, a.blocks[res.index])         # (a built film's camera follows at once)
        said = list(res.said)
        if animation.is_stale(scene) or scene.fresing.anim_baked != a.name:
            said.append("Press Build & play to see it")
        if said:
            self.report({"INFO"}, ". ".join(x.rstrip(".") for x in said))
        _redraw(context)
        return {"FINISHED"}


class FRESING_PT_camera_tiles(bpy.types.Panel):
    """The ready-made camera moves as pictures: each fits itself to the machine"""

    bl_label = "Ready-made"
    bl_space_type = "VIEW_3D"
    bl_region_type = "HEADER"                # (only ever a popover: no tab of the side panel)
    bl_ui_units_x = 20                   # (three beside each other: thirteen two by two are higher than a HD screen)

    @classmethod
    def unregister(cls):
        if _ICONS[0] is not None:
            from bpy.utils import previews
            previews.remove(_ICONS[0])
            _ICONS[0] = None

    def draw(self, context):
        layout = self.layout
        b = _anim_and_step(context)[1]
        now = b.mv_kind if b is not None and b.kind == camera_moves.KIND else ""
        grid = layout.grid_flow(row_major=True, columns=3, even_columns=True, even_rows=True)
        for k in cm.KINDS.values():
            cell = grid.column(align=True)
            cell.template_icon(icon_value=tile(k.id), scale=5.0)
            cell.operator("fresing.camera_ready_made", text=k.label, depress=k.id == now,
                          icon="CHECKMARK" if k.id == now else "NONE").move = k.id
        if now:
            layout.separator()
            layout.operator("fresing.camera_plain", icon="LOOP_BACK")


class FRESING_MT_camera_moves_add(bpy.types.Menu):
    """Ready-made camera moves that fit the machine by themselves: the step goes in at the playhead"""

    bl_idname = "FRESING_MT_camera_moves_add"
    bl_label = "Camera moves"

    def draw(self, context):
        for k in cm.KINDS.values():
            self.layout.operator("fresing.camera_move_add", text=k.label).move = k.id


CLASSES = (FRESING_OT_camera_ready_made, FRESING_OT_camera_plain, FRESING_OT_camera_move_turn,
           FRESING_OT_camera_move_side, FRESING_OT_camera_move_part, FRESING_OT_camera_move_note,
           FRESING_OT_camera_move_add, FRESING_PT_camera_tiles, FRESING_MT_camera_moves_add)
