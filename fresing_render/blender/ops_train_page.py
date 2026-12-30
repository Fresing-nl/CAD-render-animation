"""The vehicle page's buttons for a train (task 0905g): which line is changed, how many of it, another behind it, turned round, taken off; in the scene: the whole train selected.

What they do: ``core/vehicles/page.Page`` (``couple``, ``count``, ``turn``, ``uncouple``) on ``core/vehicles/train_row.py``; how it is drawn: ``ui_truck_page.draw_train``; how it
comes into the project: ``vehicle_rail.py``."""
from __future__ import annotations

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from ..core.vehicles import train_row as R
from ..core.words import plural
from . import ops_truck_page as T, ops_vehicles as O, vehicle_rail as VR


def line_of(p) -> tuple:
    """(first, behind the last) of the line that is chosen."""
    return next((a, b) for a, b in R.groups(p.whole) if a <= p.at < b)


class _Train(O._Page):
    @classmethod
    def poll(cls, context):
        return super().poll(context) and O.page().train and not O.page().one


class FRESING_OT_veh_couple(_Train, bpy.types.Operator):
    """Couples it behind the line that is chosen"""
    bl_idname = "fresing.veh_couple"
    bl_label = "Couple it on"

    what: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        got = next((q for q in R.picks() if q[0] == properties.what), None)
        if got is None or O.page() is None:
            return cls.__doc__
        why = O.page().does_not_couple(properties.what)
        return f"{got[1]} does not go behind the chosen line. {why}" if why else f"Couples it behind the chosen line. {got[1]}: {got[2][:1].lower() + got[2][1:] or 'as it comes'}"

    def execute(self, context):
        O.page().couple(self.what)
        return self.done()


class FRESING_OT_veh_uncouple(_Train, bpy.types.Operator):
    """Takes this line out of the train; what is behind it moves up"""
    bl_idname = "fresing.veh_uncouple"
    bl_label = "Take out"

    at: IntProperty(default=0, min=0, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        O.page().uncouple(min(self.at, len(O.page().row) - 1))
        return self.done()


class FRESING_OT_veh_turn(_Train, bpy.types.Operator):
    """Turns it round: its front looks to the train's rear. A train in one piece turns whole, of a line of wagons the first one"""
    bl_idname = "fresing.veh_turn"
    bl_label = "Turn round"

    at: IntProperty(default=0, min=0, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        O.page().turn(min(self.at, len(O.page().row) - 1))
        return self.done()


class FRESING_OT_veh_alike(_Train, bpy.types.Operator):
    """What you choose on this page goes to every vehicle of this kind in the train, or only to the one that is shown"""
    bl_idname = "fresing.veh_alike"
    bl_label = "Change all alike"

    on: BoolProperty(default=True, options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return "What you choose from now on goes to every vehicle of this kind in the train. A number counts up from one to the next" if properties.on else \
            "What you choose from now on goes only to the one that is shown: the arrows beside this step through the line"

    def execute(self, context):
        O.page().alike = self.on
        return self.done()


class FRESING_OT_veh_cars(_Train, bpy.types.Operator):
    """Gives this train in one piece so many cars. Its paint stays"""
    bl_idname = "fresing.veh_cars"
    bl_label = "So many cars"

    n: IntProperty(default=1, min=1, options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        p = O.page()
        p.count(line_of(p)[0], self.n)
        return self.done()


class FRESING_OT_veh_train_select(O._Base, bpy.types.Operator):
    """Selects every vehicle of the train this one stands in: then Change…, Remove and Lamps are for all of it"""
    bl_idname = "fresing.veh_train_select"
    bl_label = "Select the whole train"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        why = O._quiet_scene(context)
        if not why and not any(VR.TRAIN in r for r in O.selected(context)[:3]):
            why = "Click a vehicle of a train in the 3D view first"
        if why:
            cls.poll_message_set(why)
        return not why

    def execute(self, context):
        got = [o for r in O.selected(context) if VR.mark(r) is not None for o in VR.those(context.scene, r)]
        for o in got:
            if o.visible_get():
                o.select_set(True)
        self.report({"INFO"}, f"{plural(len({o.name for o in got}), 'vehicle')} selected")
        return {"FINISHED"}


CLASSES = (FRESING_OT_veh_couple, FRESING_OT_veh_uncouple, FRESING_OT_veh_turn, FRESING_OT_veh_alike, FRESING_OT_veh_cars, FRESING_OT_veh_train_select)


def register() -> None:
    def get(_self):
        p = O.page()
        return R.many(p.whole, *line_of(p)) if p is not None and p.train else 1

    def put(_self, n):
        p = O.page()
        if p is not None and p.train and not p.one and n != get(None):
            p.count(line_of(p)[0], n)
            O.ready()
    bpy.types.WindowManager.fr_v_count = IntProperty(name="How many", min=1, max=R.MOST, get=get, set=put,
                                                     description="How many of these stand behind one another: drag it, or click it and type a number. Each new one gets a number, "
                                                                 f"dirt and containers of its own kind. A train has at most {R.MOST} vehicles")


def unregister() -> None:
    if hasattr(bpy.types.WindowManager, "fr_v_count"):
        del bpy.types.WindowManager.fr_v_count
