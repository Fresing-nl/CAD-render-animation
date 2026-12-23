"""The buttons of 5 Scene & Render > Let it float (task 0840b)."""

from __future__ import annotations

import bpy

from . import animation, floaters

BUILT_OFF = "The built animation was taken off: press Build & play again."


def _redraw(context) -> None:
    for area in getattr(context.screen, "areas", []) if context.screen else []:
        area.tag_redraw()


def _take_build_off(scene) -> str:
    if animation.has_keys(scene):
        animation.clear_keys(scene)
        return " " + BUILT_OFF
    return ""


class FRESING_OT_float_add(bpy.types.Operator):
    """Puts what is selected in the water: it lies as deep as its weight makes it, and the waves move it once you press
    Build & play. Then set its weight, or when it is let go, below"""

    bl_idname = "fresing.float_add"
    bl_label = "Let it float"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.mode == "OBJECT"

    def execute(self, context):
        scene = context.scene
        objs, why = floaters.targets(context)
        if not objs:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        new = [ob for ob in objs if floaters.item_of(scene, ob) is None]
        if not new:
            fl = floaters.settings(scene)
            fl.index = next(i for i, it in enumerate(fl.items) if it.obj == objs[0])
            self.report({"INFO"}, f"{floaters.name_of(objs[0])} floats already: it is picked in the list")
            return {"FINISHED"}
        off = _take_build_off(scene)
        rows = floaters.add(scene, new)
        from ..core.words import plural
        it = floaters.settings(scene).items[rows[0]]
        text = f"{it.name}: {floaters.words(scene, it)[0]}." if len(rows) == 1 else f"{plural(len(rows), 'thing')} in the water."
        if floaters.sea_object() is None:
            text += " There is no sea yet: pick the Open sea in Background & surroundings."
        scene.fresing.last_message = text + off
        self.report({"INFO"}, text + off)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_float_remove(bpy.types.Operator):
    """The picked thing no longer floats: it goes back to where it stood before"""

    bl_idname = "fresing.float_remove"
    bl_label = "Take it out of the water"
    bl_options = {"REGISTER", "UNDO"}

    selected: bpy.props.BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"},
                                     description="What is selected in the view, not the row picked in the list")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and len(floaters.items(context.scene)) > 0

    def execute(self, context):
        scene = context.scene
        fl = floaters.settings(scene)
        objs = floaters.targets(context)[0] if self.selected else \
            [fl.items[fl.index].obj] if 0 <= fl.index < len(fl.items) else []
        if not any(it.obj in objs for it in fl.items):
            self.report({"WARNING"}, "Pick a thing in the list first")
            return {"CANCELLED"}
        off = _take_build_off(scene)
        names = [it.name for it in fl.items if it.obj in objs]
        floaters.remove(scene, objs)
        self.report({"INFO"}, f"{names[0] if len(names) == 1 else f'{len(names)} things'} out of the water, back in place.{off}")
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_float_release_step(bpy.types.Operator):
    """Lets it go when the step picked in 6 Animation ends – for example the step that lowers it to the water"""

    bl_idname = "fresing.float_release_step"
    bl_label = "At the end of the picked step"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        fl = floaters.settings(scene) if scene is not None else None
        return fl is not None and 0 <= fl.index < len(fl.items) and cls._step(scene) is not None

    @staticmethod
    def _step(scene):
        s = scene.fresing
        if not 0 <= s.animations_index < len(s.animations):
            return None
        a = s.animations[s.animations_index]
        return a.blocks[a.blocks_index] if 0 <= a.blocks_index < len(a.blocks) else None

    def execute(self, context):
        fl = floaters.settings(context.scene)
        it, b = fl.items[fl.index], self._step(context.scene)
        it.start = "RELEASE"
        it.release = b.start + b.duration
        self.report({"INFO"}, f"{it.name} is let go at {it.release:.2f} s, the end of '{b.name}'"
                    if getattr(b, "name", "") else f"{it.name} is let go at {it.release:.2f} s")
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_float_add, FRESING_OT_float_remove, FRESING_OT_float_release_step)
