"""The buttons of 4 Motion > Ready moves (task 0884j). The work: vehicle_moves.py (what a vehicle can do) and vehicle_scenes.py (the ready sequences).
Every button also runs without a mouse (``"EXEC_DEFAULT"`` with ``vehicle`` / ``other`` = an object's name)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, FloatVectorProperty, StringProperty

from ..core import vehicle_moves as M
from . import drive as DR, vehicle_moves as VM, vehicle_rig as VR, vehicle_scenes as VS
from .ops_vehicle_combos import _Click, _Op, _redraw, top_of

SAID: dict = {}                          # a vehicle's uid -> what the last look for something in the way said (this session only)


def chosen(context):
    """The vehicle the panel is about: the selected one, else the one whose moves were used last. -> its top object, or None."""
    scene, ob = context.scene, context.view_layer.objects.active
    if ob is not None:
        try:
            top = VM.top_of(scene, ob) if ob.select_get() else None
        except RuntimeError:
            top = None
        if top is not None:
            return top
    its = VM.listed(scene)
    rig = VR.active(scene)
    rig = next((r for r in its if rig is not None and r.uid == rig.uid), its[-1] if its else None)
    return rig.top if rig is not None else None


def build(scene, ident: str, ob, other=None, dock=None) -> str:
    """A ready sequence behind the film. -> what to say."""
    a, said = VS.build(scene, ident, ob, other=other, dock=dock)
    q = next(q for q in M.SEQUENCES if q.id == ident)
    return " ".join([f"'{q.title}' stands in '{a.name}' as ordinary steps: Build & play shows it, 6 Animation changes them.", *said])


class _OnVehicle(_Op):
    vehicle: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The vehicle's top object; empty: the selected one")

    def the(self, context):
        ob = context.scene.objects.get(self.vehicle) if self.vehicle else chosen(context)
        top = VM.top_of(context.scene, ob) if ob is not None else None
        if top is None:
            raise RuntimeError("Select a truck, trailer or van first")
        return top

    def rig(self, context):
        rig = VM.rig_of(context.scene, self.the(context))
        if rig is None or not VM.moves_of(context.scene, rig):
            raise RuntimeError("Press Find its moves first")
        return rig


class FRESING_OT_moves_find(_OnVehicle, bpy.types.Operator):
    """Reads what the selected truck, trailer or van can do – doors, ramps, tail lift, tipping body, legs, air springs, lifting axle … – and gives each a slider.
    Pressed again after you changed the vehicle, it makes them again and keeps the sliders where they stand"""

    bl_idname = "fresing.moves_find"
    bl_label = "Find its moves"

    def work(self, context, scene):
        top = self.the(context)
        rig = VM.make(scene, top)
        SAID.pop(rig.uid, None)
        got = [lm.name.rpartition(": ")[2].lower() for _i, lm in VM.moves_of(scene, rig)]
        return f"{VM.short_name(rig.top)}: {', '.join(got)}"


class FRESING_OT_moves_remove(_OnVehicle, bpy.types.Operator):
    """Takes these sliders and the joints behind them away. The vehicle stands as it was made and keeps its wheels; steps in 6 Animation that used them move nothing any more"""

    bl_idname = "fresing.moves_remove"
    bl_label = "Remove its moves"

    def work(self, context, scene):
        DR.still(scene)
        rig = self.rig(context)
        SAID.pop(rig.uid, None)
        name = VM.short_name(rig.top)
        VM.remove(scene, rig)
        return f"The moves of '{name}' are gone"


class FRESING_OT_moves_step(_OnVehicle, bpy.types.Operator):
    """Adds this move to the animation (6 Animation), at its end: from where it then stands to open. Pressed again it adds the way back"""

    bl_idname = "fresing.moves_step"
    bl_label = "Add to animation"

    move: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The move")

    def work(self, context, scene):
        from . import animation
        lm = VM.move(scene, self.rig(context), self.move)
        if lm is None:
            raise RuntimeError("This vehicle has not that move: press Make them again")
        a = animation.active(scene)
        last = [b.lead_to for b in a.blocks if b.enabled and b.kind == "LEAD" and b.lead == lm.name] if a is not None else []
        to = 0.0 if (last[-1] if last else lm.position) >= 99.5 else 100.0
        a, b = VM.step(scene, lm, to)
        return f"'{lm.name}' to {to:.0f} % at {b.start:.1f} s in '{a.name}': Build & play shows it"


class FRESING_OT_moves_check(_OnVehicle, bpy.types.Operator):
    """Looks whether anything is in the way of its moves: a door into a wall, a ramp into the ground. Before Build & play it tries every slider where the vehicle
    stands now; in a built film it looks at every ready move where the vehicle stands at that time. Nothing is changed"""

    bl_idname = "fresing.moves_check"
    bl_label = "Is anything in the way?"

    def work(self, context, scene):
        from . import animation
        rig = self.rig(context)
        a = animation.active(scene)
        if animation.has_keys(scene) and a is not None:
            got = VM.in_the_film(scene, a)
            text = "; ".join(f"{at:.1f} s: {m.words}" for _n, at, m in got) or "The film: nothing is in the way of the ready moves"
        else:
            got = [m for _i, lm in VM.moves_of(scene, rig) for m in (VM.in_the_way(scene, rig, lm, 100.0 if lm.position < 50 else 0.0),) if m is not None]
            text = "; ".join(m.words for m in got) or "Nothing is in the way where it stands"
        SAID[rig.uid] = (bool(got), text)
        if got:
            self.report({"WARNING"}, text)
            _redraw()
            return ""
        return text


class FRESING_OT_moves_scene(_Click, bpy.types.Operator):
    """Puts a ready sequence at the end of the animation: ordinary steps you can change afterwards"""

    bl_idname = "fresing.moves_scene"
    bl_label = "Ready sequence"
    _TEXT, _NOTE = "Click it.", "{name}"

    vehicle: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The vehicle's top object; empty: the selected one")
    scene_id: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Which sequence")
    other: StringProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The trailer or the machine it is about")
    dock: FloatVectorProperty(size=3, options={"HIDDEN", "SKIP_SAVE"}, description="The wall: x, y, the way out of it")
    has_dock: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Is a wall given?")

    @classmethod
    def description(cls, context, props):
        q = next((q for q in M.SEQUENCES if q.id == props.scene_id), None)
        ask = {"trailer": ". Press it, then click the trailer", "machine": ". Press it, then click the machine"}
        return f"{q.says}{ask.get(q.asks, '')}" if q is not None else " ".join((cls.__doc__ or "").split())

    def invoke(self, context, event):
        q = next((q for q in M.SEQUENCES if q.id == self.scene_id), None)
        if q is None or q.asks not in ("trailer", "machine") or self.other:
            return self.execute(context)
        ob = chosen(context)
        self.vehicle = self.vehicle or (ob.name if ob is not None else "")
        self._TEXT = f"Click the {q.asks}."
        return self.ask(context)

    def again(self):
        return {"vehicle": self.vehicle, "scene_id": self.scene_id}

    def take(self, context, ob, _loc):
        self.other = top_of(context.scene, ob).name

    def work(self, context, scene):
        ob = scene.objects.get(self.vehicle) if self.vehicle else chosen(context)
        if ob is None:
            raise RuntimeError("Select a truck, trailer or van first")
        return build(scene, self.scene_id, ob, scene.objects.get(self.other), tuple(self.dock) if self.has_dock else None)


CLASSES = (FRESING_OT_moves_find, FRESING_OT_moves_remove, FRESING_OT_moves_step, FRESING_OT_moves_check, FRESING_OT_moves_scene)
