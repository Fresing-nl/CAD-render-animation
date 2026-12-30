"""The vehicle page's buttons for a truck with its trailers (task 0884m): which of them is changed, another trailer, none, one paint, kept as it is.

What they do: ``core/vehicles/page.Page`` (``look_at``, ``hang``, ``take_off``, ``same_paint``, ``hold``); how it is drawn: ``ui_truck_page.draw_row``; how it comes into the
project: ``vehicle_trains.py``."""
from __future__ import annotations

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from ..core.vehicles import combination as C, own as OW, page as PG, spec as SP
from . import ops_truck_page as T, ops_vehicles as O


def trailers() -> list:
    """[(name, spec, {what the button is told}, its file)]: the user's own trailers, every design, the ready ones."""
    out = [(r.name, r.sp, {"path": r.path}) for r in T.rows() if r.sp is not None and SP.trait(r.sp, "hitch") is not None]
    out += [(d.title, PG.sample(d), {"design": d.id}) for d in PG.designs("trailer")]
    return out + [(n, sp, {"ready": i}) for i, n, sp in OW.ready() if SP.trait(sp, "hitch") is not None]


def _of(properties) -> tuple:
    return next(((n, sp) for n, sp, words in trailers() if all(getattr(properties, k) == v for k, v in words.items())), ("", None))


class FRESING_OT_veh_row(O._Page, bpy.types.Operator):
    """Shows this one's choices: what you pick, paint and lock from now on is for it. The others stay as they are"""
    bl_idname = "fresing.veh_row"
    bl_label = "Change this one"

    at: IntProperty(default=0, min=0, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        O.page().look_at(self.at)
        O.PAGE["show"] = None
        return self.done()


class FRESING_OT_veh_hang(O._Page, bpy.types.Operator):
    """Hangs this trailer behind the truck"""
    bl_idname = "fresing.veh_hang"
    bl_label = "Hang it on"

    at: IntProperty(default=1, min=1, options={"SKIP_SAVE", "HIDDEN"})
    design: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    path: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    ready: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        name, sp = _of(properties)
        if sp is None or O.page() is None:
            return cls.__doc__
        why = O.page().does_not_hang(properties.at, sp)
        return f"{name} does not fit now: {why}. Pick it anyway and the truck gives way where it can" if why else f"Hangs it behind the truck: {name}"

    def execute(self, context):
        sp = _of(self)[1]
        if sp is None:
            return {"CANCELLED"}
        if O.page().hang(self.at, sp):
            T.show("trailers", str(O.page().at))
        return self.done()


class FRESING_OT_veh_take_off(O._Page, bpy.types.Operator):
    """Takes this trailer off. The truck stays as it is"""
    bl_idname = "fresing.veh_take_off"
    bl_label = "Take off"

    at: IntProperty(default=1, min=1, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        O.page().take_off(self.at)
        O.PAGE["show"] = None
        return self.done()


class FRESING_OT_veh_hold(O._Page, bpy.types.Operator):
    """Locked: Random leaves all of this vehicle as it is. Click to lock or unlock"""
    bl_idname = "fresing.veh_hold"
    bl_label = "Keep it"

    at: IntProperty(default=0, min=0, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        O.page().hold(self.at)
        return self.done()


class FRESING_OT_veh_one_paint(O._Page, bpy.types.Operator):
    """The truck's paint runs on over the trailer: one colour, one line from the bumper to the rear. It follows when you paint the truck. Press again, or
    paint the trailer, and it has a paint of its own"""
    bl_idname = "fresing.veh_one_paint"
    bl_label = "Truck's paint on the trailer"

    on: BoolProperty(default=True, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return super().poll(context) and len(O.page().row) > 1

    def execute(self, context):
        p = O.page()
        was, p.at = p.at, max(1, p.at)
        p.same_paint(self.on)
        p.at = was
        return self.done()


CLASSES = (FRESING_OT_veh_row, FRESING_OT_veh_hang, FRESING_OT_veh_take_off, FRESING_OT_veh_hold, FRESING_OT_veh_one_paint)
