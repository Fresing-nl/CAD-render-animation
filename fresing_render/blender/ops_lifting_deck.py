"""The buttons of cranes on a ship's deck (task 0858b): the no-go areas of a placed crane, and "This is a crane of this
vessel". What they do: ``lifting_deck.py``."""

from __future__ import annotations

import math

import bpy
from bpy.props import FloatProperty, IntProperty, StringProperty

from ..core.words import plural
from . import lifting, lifting_deck as LDK


def _crane(context):
    scene = getattr(context, "scene", None)
    return lifting.active_crane(scene) if scene is not None and hasattr(scene, "fresing") else None


def _slews(context) -> bool:
    c = _crane(context)
    if c is None:
        return False
    try:
        return lifting.rig_of(c).role.get("slew") is not None
    except Exception:  # noqa: BLE001
        return False


def _redraw():
    from .ops_lifting import _redraw as r
    r()


class _Slews:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _slews(context)


class FRESING_OT_lifting_areas_propose(_Slews, bpy.types.Operator):
    """Looks at what stands on the same vessel within the boom's reach and higher than its foot – the house, a mast, another
    crane – and lists each as a no-go area, 1 m wider on both sides. It takes the place of the areas in the list; change or
    remove any of them. The slew range stays as it is"""
    bl_idname = "fresing.lifting_areas_propose"
    bl_label = "Propose from the ship"

    def execute(self, context):
        c = _crane(context)
        try:
            got = LDK.propose(context.scene, c)
        except (ValueError, lifting.LR.ReachError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        n = got["areas"]
        text = f"{plural(n, 'no-go area')} proposed for {c.name}: check each" if n else \
            f"Nothing within {c.name}'s reach stands higher than the foot of its boom"
        if got["among"]:
            text += f". It stands right among {', '.join(got['among'][:3])}: type those areas yourself"
        lifting.say(context.scene, text + ".", "equip", warn=bool(got["among"]))
        self.report({"INFO"}, text)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_area_add(_Slews, bpy.types.Operator):
    """Adds a no-go area to the list, 30° wide where the boom points now. Type its name and its two angles"""
    bl_idname = "fresing.lifting_area_add"
    bl_label = "Add a no-go area"

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    first: FloatProperty(options={"SKIP_SAVE", "HIDDEN"}, subtype="ANGLE")
    last: FloatProperty(options={"SKIP_SAVE", "HIDDEN"}, subtype="ANGLE")

    def execute(self, context):
        c = _crane(context)
        a, b = math.degrees(self.first), math.degrees(self.last)
        if abs(b - a) < 1e-6:
            a = round((LDK.angle(context.scene, c) or 0.0) % 360.0) - 15.0
            b = a + 30.0
        LDK.add_area(context.scene, c, self.name, a, b)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_area_remove(_Slews, bpy.types.Operator):
    """Takes this no-go area out of the list"""
    bl_idname = "fresing.lifting_area_remove"
    bl_label = "Remove"

    index: IntProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        c = _crane(context)
        if not 0 <= self.index < len(c.areas):
            return {"CANCELLED"}
        c.areas.remove(self.index)
        LDK._touch(context.scene)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_areas_keep(_Slews, bpy.types.Operator):
    """The slew range and the no-go areas in the list hold on what the crane stands on now: they count again"""
    bl_idname = "fresing.lifting_areas_keep"
    bl_label = "They hold here"

    def execute(self, context):
        LDK.they_hold(context.scene, _crane(context))
        _redraw()
        return {"FINISHED"}


class FRESING_OT_crane_adopt(bpy.types.Operator):
    """The crane you set up is drawn in the vessel's own model: saves its file to your library (without a copy of the ship) and
    puts it into 8 Lifting plan as a crane of this vessel. Its joints stay as you made them; the ship can get another crane"""
    bl_idname = "fresing.crane_adopt"
    bl_label = "This is a crane of this vessel"
    bl_options = {"REGISTER", "UNDO"}

    library: StringProperty(default="", options={"SKIP_SAVE", "HIDDEN"},
                            description="The folder its file goes into (empty: your first Lifting equipment folder)")

    @classmethod
    def poll(cls, context):
        from . import setup_crane as SC
        return SC.model_root(context.scene) is not None and not SC.check_running(context.scene)

    def execute(self, context):
        from . import lifting_rig_out, setup_crane as SC
        cs = SC.settings(context.scene)
        try:
            path = lifting_rig_out.save(context.scene, self.library or lifting.user_folder(), in_ship=True)
            c = LDK.adopt(context.scene, path)
        except (RuntimeError, ValueError, lifting.LL.LibraryError) as exc:
            cs.message = str(exc)
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        text = f"{c.name} is a crane of {LDK.on(context.scene, c).name}: it is in 8 Lifting plan > Equipment"
        cs.message = text + ". Set up the next one from the step Slew, or close this window."
        lifting.say(context.scene, text + ".", "equip")
        self.report({"INFO"}, text)
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_lifting_areas_propose, FRESING_OT_lifting_area_add, FRESING_OT_lifting_area_remove,
           FRESING_OT_lifting_areas_keep, FRESING_OT_crane_adopt)
