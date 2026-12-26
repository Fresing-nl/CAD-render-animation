"""Buttons of 4 Motion > What a vehicle can do (task 0888f). The work: vehicle_moves.py; the panel: ui_vehicle_moves.py."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty

from . import vehicle_moves as VM, vehicles as B

BUSES = [("city", "City bus", "A low city bus of 12 m with a charging arm: it kneels, opens its doors and lays its ramp out"),
         ("articulated", "Articulated bus", "A city bus of 18 m that bends in the middle: its rear half follows on a path"),
         ("regional", "Regional bus", "A bus for longer lines: high floor, doors that swing out"),
         ("coach", "Coach", "A high coach: luggage flaps on both sides, doors that swing out, a wheelchair lift"),
         ("old_city", "Old city bus", "A city bus of the old kind with folding doors")]
MORE = {"city": {"on_roof": ("arm",)}, "coach": {"at_side": ("lift",)}}


def current(context):
    """The vehicle the panel is about: the clicked one, else the only one."""
    root = B.of(context.active_object) if context.active_object is not None else None
    if root is not None:
        return root
    got = VM.listed(context.scene)
    return got[0] if len(got) == 1 else None


class _Op:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if context.scene is None or not hasattr(context.scene, "fresing"):
            return False
        if current(context) is None:
            cls.poll_message_set("Click a vehicle in the view first")
            return False
        return True

    def execute(self, context):
        try:
            text = self.work(context, context.scene, current(context))
        except (RuntimeError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        if text:
            self.report({"INFO"}, text)
        from .ops_setup import redraw_all
        redraw_all()
        return {"FINISHED"}


class _Made(_Op):
    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        if not VM.is_made(current(context)):
            cls.poll_message_set("Press Make its moves first")
            return False
        return True


def _pick(context, root) -> None:
    for o in context.selected_objects:
        o.select_set(False)
    ob = next(iter(VM._parts(root).values()), root)
    ob = VM._parts(root).get("body", ob)
    ob.select_set(True)
    context.view_layer.objects.active = ob


class FRESING_OT_bus_add(bpy.types.Operator):
    """Adds an invented bus beside the machine, with everything on it that moves: pick it below, then try its sliders"""

    bl_idname = "fresing.bus_add"
    bl_label = "Add a bus"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Bus", items=BUSES, description="Which bus is added")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and hasattr(context.scene, "fresing")

    def execute(self, context):
        root = add_bus(context.scene, self.kind)
        _pick(context, root)
        self.report({"INFO"}, f"'{root.name}' stands beside the machine: move its sliders, or press Stop here")
        return {"FINISHED"}


def add_bus(scene, kind: str, at=None, heading: float = 0.0, name: str = "", **choices):
    """A bus with its moves and its wheels. ``at`` None: beside what is there."""
    from ..core.vehicles import spec as SP
    from . import joints, surroundings, vehicle_rig as VR
    sp = SP.change(SP.new("bus", design="bus_" + kind), **{**MORE.get(kind, {}), **choices})
    if at is None:
        lows = [o.matrix_world.translation.y for o in VM.listed(scene)]
        y = min([-joints._model_size(scene) if scene.fresing.model_count else 5.0, *lows]) - 5.0
        at = (0.0, y, surroundings.floor_height(scene))
    root = B.add(scene, sp, at, heading, name, parts=True)
    bpy.context.view_layer.update()
    root = VM.set_up(scene, root)
    VR.set_up(scene, root, B.rig(root))
    bpy.context.view_layer.update()
    return root


class FRESING_OT_vehicle_moves_make(_Op, bpy.types.Operator):
    """Gives the clicked vehicle a slider for everything on it that moves: doors, ramp, flaps, kneeling. Each is a lead motion you
    can play and put on the time line"""

    bl_idname = "fresing.vehicle_moves_make"
    bl_label = "Make its moves"

    def work(self, context, scene, root):
        root = VM.set_up(scene, root)
        _pick(context, root)
        return f"'{root.name}' has {len(VM.leads_of(scene, root))} moves: drag a slider"


class FRESING_OT_vehicle_moves_remove(_Made, bpy.types.Operator):
    """Takes the vehicle's moves away again: its sliders, their joints and their steps' motions. The vehicle stays, everything on it shut"""

    bl_idname = "fresing.vehicle_moves_remove"
    bl_label = "Remove its moves"

    def work(self, context, scene, root):
        VM.take_off(scene, root)
        return f"The moves of '{root.name}' are gone"


class FRESING_OT_vehicle_move_step(_Made, bpy.types.Operator):
    """Puts this move on the time line, from the moment shown now. Press it again later on for the way back"""

    bl_idname = "fresing.vehicle_move_step"
    bl_label = "Put on the time line"

    move: StringProperty(default="", options={"SKIP_SAVE"}, description="Which move")

    def work(self, context, scene, root):
        from . import animation, lead_motions as LM
        lm = VM.leads_of(scene, root).get(self.move)
        if lm is None:
            raise RuntimeError("This move is gone: press Make its moves again")
        a = VM._anim(scene)
        done = [b for b in a.blocks if b.kind == "LEAD" and b.lead == lm.name]
        to = 0.0 if done and done[-1].lead_to >= 50.0 else 100.0
        t = max(VM.now(scene, a), max((animation.block_end(b) for b in done), default=0.0))
        LM.add_step(scene, a, lm, 100.0 - to, to, start=t)
        return f"'{lm.name}' {'goes back' if to == 0 else 'starts'} at {t:.1f} s. Build & play shows it"


class FRESING_OT_vehicle_stop_here(_Made, bpy.types.Operator):
    """Puts a whole stop on the time line, from the moment shown now: it kneels, opens its doors, lays the ramp out, stands, and
    puts everything back. Every part of it is a step of its own you can move or change afterwards"""

    bl_idname = "fresing.vehicle_stop_here"
    bl_label = "Stop here"

    def work(self, context, scene, root):
        s, a = scene.fresing, VM._anim(scene)
        place, said = VM.look_round(scene, root)
        said += VM.set_place(scene, root, place)
        t = VM.now(scene, a)
        VM.stop_here(scene, root, t, s.vehicle_stand, s.vehicle_ramp, a)
        if said:
            self.report({"WARNING"}, ". ".join(dict.fromkeys(said)))
        return f"The stop starts at {t:.1f} s and takes {VM.seconds_of_stop(root, s.vehicle_stand, s.vehicle_ramp):.0f} s. Build & play shows it"


class FRESING_OT_vehicle_stop_at(_Made, bpy.types.Operator):
    """The bus stops at the clicked point of its path: it brakes, waits there as long as the stop takes, and its doors, ramp and
    indicators go with it. Click a point of its path in the view first"""

    bl_idname = "fresing.vehicle_stop_at"
    bl_label = "Stop at this point"

    @classmethod
    def poll(cls, context):
        if not super().poll(context):
            return False
        if VM.picked(context.scene, current(context)) is None:
            cls.poll_message_set("Click a point of its path in the view first (4 Motion > Drive along a path)")
            return False
        return True

    def work(self, context, scene, root):
        s = scene.fresing
        item, i, j = VM.picked(scene, root)
        at = VM.stop_on_path(scene, root, item, i, j, s.vehicle_stand, s.vehicle_ramp)
        for text in dict.fromkeys(VM.SAID):
            self.report({"WARNING"}, text)
        return f"It stops there at {VM._anim(scene).blocks[at[0]].start:.1f} s. Build & play shows it"


class FRESING_OT_vehicle_look_round(_Made, bpy.types.Operator):
    """Looks at what stands around the bus: how high the kerb is, how high the rails of a charging mast hang, what is in the way of a
    door. The ramp and the charging arm then go exactly that far"""

    bl_idname = "fresing.vehicle_look_round"
    bl_label = "Measure kerb and mast"

    def work(self, context, scene, root):
        place, said = VM.look_round(scene, root)
        said += VM.set_place(scene, root, place)
        if said:
            self.report({"WARNING"}, ". ".join(dict.fromkeys(said)))
        return f"Kerb {place.kerb * 100:.0f} cm, rails {place.contact:.2f} m above the road"


CLASSES = (FRESING_OT_bus_add, FRESING_OT_vehicle_moves_make, FRESING_OT_vehicle_moves_remove, FRESING_OT_vehicle_move_step, FRESING_OT_vehicle_stop_here,
           FRESING_OT_vehicle_stop_at, FRESING_OT_vehicle_look_round)
