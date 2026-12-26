"""Operators of 5 Scene & Render > Vessel motion (task 0085)."""

from __future__ import annotations

import bpy
from mathutils import Vector

from ..core import units_text as ut
from ..core.words import plural
from . import build, vessel_motion, vessel_sail


def _redraw(context) -> None:
    for area in getattr(context.screen, "areas", []) if context.screen else []:
        area.tag_redraw()


class FRESING_OT_vessel_pivot_pick(bpy.types.Operator):
    """Click the point the vessel should turn about (on the deck, the machine or the water). Most vessels turn
    about a point at the waterline near their middle. Esc cancels"""

    bl_idname = "fresing.vessel_pivot_pick"
    bl_label = "Pick the pivot"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return vessel_motion.effective(context.scene)

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        context.window.cursor_modal_set("EYEDROPPER")
        context.workspace.status_text_set(
            "Click the point the vessel turns about.  Esc / right-click: cancel.  Middle mouse / scroll: move the view")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        from .ops_motion import _raycast, over_panel
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = _raycast(context, event)
        if res is None:
            context.workspace.status_text_set("Missed: click the deck, the machine or the water. Esc: cancel")
            return {"RUNNING_MODAL"}
        ob, _index, loc, _normal = res
        self._end(context)
        scene = context.scene
        moving = any(c.name in vessel_motion.CONSTRAINTS for p in _chain(ob) for c in p.constraints)
        point = vessel_motion.to_rest(scene, loc) if moving else Vector(loc)
        _set_pivot(scene, point)
        self.report({"INFO"}, f"The vessel turns about {_where(point)}")
        _redraw(context)
        return {"FINISHED"}

    def execute(self, context):              # scripts and tests: the automatic point
        scene = context.scene
        v = vessel_motion.settings(scene)
        v.pivot_mode = "AUTO"
        p = vessel_motion.pivot(scene)
        if p is None:
            return {"CANCELLED"}
        _set_pivot(scene, p)
        return {"FINISHED"}


def _chain(ob):
    while ob is not None:
        yield ob
        ob = ob.parent


def _where(p) -> str:
    return f"x {ut.m(p.x, 1)}, y {ut.m(p.y, 1)}, z {ut.m(p.z, 1)}"


def _set_pivot(scene, point) -> None:
    v = vessel_motion.settings(scene)
    v.pivot = tuple(point)
    v.pivot_mode = "PICK"
    scene.fresing.last_message = f"Vessel motion: turns about {_where(Vector(point))}"


def _picked(context) -> list:
    objs = [ob for ob in context.selected_objects if ob.get(build.PROP_KIND) in build.MODEL_KINDS]
    ob = context.active_object
    if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob not in objs:
        objs.append(ob)
    return objs


class FRESING_OT_vessel_still_add(bpy.types.Operator):
    """The selected subassemblies (or parts) keep their place while the vessel moves. Select them in the view or in
    2 Structure first. Still: no motion at all. Level: no roll or pitch, but it rises and falls with the vessel"""

    bl_idname = "fresing.vessel_still_add"
    bl_label = "Keep the selection still"
    bl_options = {"REGISTER", "UNDO"}

    mode: bpy.props.EnumProperty(items=vessel_motion.MODES, default="STILL",
                                 description="How the selection keeps its place")

    @classmethod
    def description(cls, context, props):
        if props is not None and props.mode == "LEVEL":
            return ("The selected subassemblies (or parts) stay level while the vessel rolls and pitches; they still "
                    "rise and fall with it (heave). Select them in the view or in 2 Structure first")
        return ("The selected subassemblies (or parts) stay where they are in the world while the vessel moves (a "
                "motion-compensated gangway, a hook that holds its place). Select them in the view or in 2 "
                "Structure first")

    @classmethod
    def poll(cls, context):
        return vessel_motion.effective(context.scene)

    def execute(self, context):
        objs = _picked(context)
        if not objs:
            self.report({"WARNING"}, "Select a subassembly first: click it in the view or in 2 Structure")
            return {"CANCELLED"}
        n = vessel_motion.add_marks(context.scene, objs, self.mode)
        what = "still" if self.mode == "STILL" else "level"
        names = ", ".join(ob.get(build.PROP_NAME, ob.name) for ob in objs[:3])
        self.report({"INFO"}, f"Stays {what}: {names}" + (" …" if len(objs) > 3 else "") if n else "Nothing changed")
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_vessel_still_remove(bpy.types.Operator):
    """The subassembly picked in the list moves with the vessel again"""

    bl_idname = "fresing.vessel_still_remove"
    bl_label = "Move with the vessel again"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        v = vessel_motion.settings(context.scene)
        return 0 <= v.still_index < len(v.still)

    def execute(self, context):
        scene = context.scene
        v = vessel_motion.settings(scene)
        v.still.remove(v.still_index)
        v.still_index = min(v.still_index, len(v.still) - 1)
        vessel_motion.sync(scene)
        vessel_motion.follow(scene)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_vessel_waves_from(bpy.types.Operator):
    """Turns the waves of the ocean type to come from the bow, the bow quarter, the side, the stern quarter or astern,
    seen from the vessel. It is the same setting as the sea's own 'Waves from' (Background & surroundings > Sea): the
    vessel moves with the sea as it is drawn"""

    bl_idname = "fresing.vessel_waves_from"
    bl_label = "Waves from"
    bl_options = {"REGISTER", "UNDO"}

    heading: bpy.props.EnumProperty(
        name="Waves from", description="Where the waves come from, seen from the vessel",
        items=[(k, v[0], v[2]) for k, v in vessel_motion.core.HEADINGS.items()])

    @classmethod
    def poll(cls, context):
        s = context.scene.fresing
        return vessel_motion.effective(context.scene) and s.sea.type != "CUSTOM"

    def execute(self, context):
        vessel_motion.set_waves_from(context.scene, self.heading)
        _redraw(context)
        return {"FINISHED"}


def _vessel_items(self, context):
    """The vessels of the list as menu items (task 0839b); kept, so Blender does not lose the texts."""
    global _VESSELS
    _VESSELS = [("ASHORE", "Stands still", "It stays where it is when the vessels sail"),
                ("NONE", "By where it stands", "It goes along with the vessel it stands on")]
    if context is not None and context.scene is not None:
        _VESSELS += [(sh.uid, sh.name, "It goes along with this vessel") for sh in vessel_sail.ships(context.scene)]
    return _VESSELS


_VESSELS: list = []


def _any_picked(context) -> list:
    objs = list(context.selected_objects)
    if context.active_object is not None and context.active_object not in objs:
        objs.append(context.active_object)
    return objs


class FRESING_OT_ship_add(bpy.types.Operator):
    """Makes the selected model a vessel of its own: it lies on the water where it is, rolls with the waves there and can
    sail along a line. What stands on it goes along. With nothing selected on the Vessel deck, the deck and the machine on
    it become the vessel"""

    bl_idname = "fresing.ship_add"
    bl_label = "Add a vessel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if context.scene.fresing.background not in vessel_motion.KINDS:
            cls.poll_message_set("Vessels need water: pick the Open sea or the Vessel deck under Background & surroundings")
            return False
        return True

    def execute(self, context):
        before = len(vessel_sail.ships(context.scene))
        try:
            sh = vessel_sail.add(context.scene, _any_picked(context))
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        if len(vessel_sail.ships(context.scene)) == before:
            self.report({"INFO"}, f"'{sh.name}' is a vessel already")
            return {"FINISHED"}
        h = vessel_sail.hull(context.scene, sh)
        self.report({"INFO"}, f"'{sh.name}' is a vessel now" + (f": {ut.m(h.length, 0)} long, {ut.m(h.beam, 1)} wide"
                                                               if h is not None else ""))
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_ship_remove(bpy.types.Operator):
    """Takes the vessel picked in the list off it. Its model and everything on it stay where they are; its line is gone"""

    bl_idname = "fresing.ship_remove"
    bl_label = "Remove the vessel"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        v = vessel_motion.settings(context.scene)
        return 0 <= v.ships_index < len(v.ships)

    def execute(self, context):
        v = vessel_motion.settings(context.scene)
        vessel_sail.remove(context.scene, v.ships[v.ships_index].uid)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_ship_goes_with(bpy.types.Operator):
    """Says what the selected models, props or lights go along with when the vessels sail: one of the vessels, or nothing
    (they stand still). Without a choice a thing goes along with the vessel it stands on"""

    bl_idname = "fresing.ship_goes_with"
    bl_label = "Goes along with"
    bl_options = {"REGISTER", "UNDO"}

    vessel: bpy.props.EnumProperty(name="Goes along with", items=_vessel_items,
                                   description="The vessel the selection goes along with, or nothing")

    @classmethod
    def poll(cls, context):
        return len(vessel_motion.settings(context.scene).ships) > 0

    def execute(self, context):
        objs = _any_picked(context)
        if any(ob.type == "CAMERA" for ob in objs):
            self.report({"WARNING"}, "A camera rides on a vessel with a Camera step set to Ride along (6 Animation)")
            objs = [ob for ob in objs if ob.type != "CAMERA"]
        if not objs:
            self.report({"WARNING"}, "Select a model or a prop first: click it in the view")
            return {"CANCELLED"}
        hung = next((ob for ob in objs if not ob.get(build.PROP_KIND) and vessel_sail.hangs_on(ob) is not None), None)
        n = vessel_sail.give(context.scene, objs, "" if self.vessel == "NONE" else self.vessel)
        vessel_motion.changed(context.scene)
        if hung is not None and not n:
            on = vessel_sail.hangs_on(hung)
            self.report({"WARNING"}, f"'{hung.name}' hangs on '{on.get(build.PROP_NAME, on.name)}' and goes where that goes")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{plural(n, 'thing')} changed" if n else "Nothing changed")
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_vessel_pivot_pick, FRESING_OT_vessel_still_add, FRESING_OT_vessel_still_remove,
           FRESING_OT_vessel_waves_from, FRESING_OT_ship_add, FRESING_OT_ship_remove, FRESING_OT_ship_goes_with)
