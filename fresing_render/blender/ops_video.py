"""Operators for the brand kit (6 Animation > Brand kit & logo; task 0018, moved there by 0062)."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import brand
from . import video


class FRESING_OT_brand_save(bpy.types.Operator):
    """Saves this brand kit (logo, colours, font, contact line) in your Brand kits folder under the name above.
    Other projects and colleagues can then load it with 'Load a kit'. An older kit of the same name is replaced"""
    bl_idname = "fresing.brand_save"
    bl_label = "Save kit"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return bool(context.scene.fresing.brand_name.strip())

    def execute(self, context):
        s = context.scene.fresing
        if brand.is_shipped(s.brand_name):
            self.report({"ERROR"}, f"'{brand.SHIPPED_NAME}' is the kit that comes with the app and cannot be "
                                   "replaced: type another name for your copy")
            return {"CANCELLED"}
        folder, _shared, problem = video.kit_folder()
        if problem:
            self.report({"ERROR"}, problem)
            return {"CANCELLED"}
        kit = video.kit_from_settings(s)
        source = bpy.path.abspath(s.brand_logo) if s.brand_logo else ""
        try:
            stored = brand.save_kit(folder, kit, source)
        except (ValueError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        s.brand_logo = brand.logo_path(folder, stored) or s.brand_logo
        self.report({"INFO"}, f"Brand kit '{stored.name}' saved")
        return {"FINISHED"}


class FRESING_OT_brand_load(bpy.types.Operator):
    """Fills in the brand kit from one saved in the library: its logo, colours, font and contact line.
    This project keeps its own copy of the settings"""
    bl_idname = "fresing.brand_load"
    bl_label = "Load a kit"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"HIDDEN"})
    folder: StringProperty(options={"HIDDEN"})

    def execute(self, context):
        folder, _shared, problem = video.kit_folder()
        folder = self.folder or folder
        kit = brand.shipped_kit() if brand.is_shipped(self.name) else brand.load_kit(folder, self.name)
        if kit is None:
            self.report({"ERROR"}, problem or f"Brand kit '{self.name}' cannot be read")
            return {"CANCELLED"}
        video.load_into_settings(context.scene.fresing, folder, kit)
        self.report({"INFO"}, f"Brand kit '{kit.name}' loaded")
        return {"FINISHED"}


class FRESING_OT_brand_delete(bpy.types.Operator):
    """Deletes the kit with the name above from the library (its logo copy too). This project keeps its settings"""
    bl_idname = "fresing.brand_delete"
    bl_label = "Delete from library"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        folder, _shared, problem = video.kit_folder()
        name = context.scene.fresing.brand_name.strip()
        return bool(name) and not brand.is_shipped(name) and not problem and brand.load_kit(folder, name) is not None

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        folder, _shared, problem = video.kit_folder()
        name = context.scene.fresing.brand_name.strip()
        if brand.is_shipped(name) or problem or not brand.delete_kit(folder, name):
            self.report({"ERROR"}, problem or "Nothing to delete")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Brand kit '{name}' deleted from the library")
        return {"FINISHED"}


class FRESING_MT_brand_kits(bpy.types.Menu):
    bl_label = "Load a kit"
    bl_description = ("The Fresing kit that comes with the app and the brand kits in your Brand kits folders (Company, "
                      "Department, Mine). Pick one to fill in the logo, colours, font and contact line")

    def draw(self, context):
        layout = self.layout
        kits = video.all_kits()
        if len(kits) == 1:
            layout.label(text="No kits of your own yet: fill in a kit and press Save kit", icon="INFO")
        for kit, folder, badge in kits:
            op = layout.operator("fresing.brand_load", text=f"{kit.name}  ·  {badge}", icon="BOOKMARKS")
            op.name, op.folder = kit.name, folder


# ---------------------------------------------------------------------------
# task 0513: Quick look (V1) and the question before a long Make (V3)
# ---------------------------------------------------------------------------

def _active_anim(context):
    from . import animation
    return animation.active(context.scene)


class FRESING_OT_make_quick_look(bpy.types.Operator):
    """Records the 3D view's own drawing of this animation through its camera as an MP4 in the Renders folder, in
    seconds: a quick look at the motion before the real render. It looks as the 3D view looks (no real light); with
    'Only a piece' on, only that piece"""
    bl_idname = "fresing.make_quick_look"
    bl_label = "Quick look"
    bl_options = {"REGISTER"}

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        if _active_anim(context) is None:
            cls.poll_message_set("Make an animation first in 6 Animation")
            return False
        return True

    def execute(self, context):
        from . import quick_look
        s = context.scene.fresing
        a = s.animations.get(self.name) if self.name else _active_anim(context)
        if a is None:
            self.report({"WARNING"}, "Make an animation first in 6 Animation")
            return {"CANCELLED"}
        try:
            info = quick_look.make(context, a)
        except RuntimeError as exc:
            s.last_message = str(exc)
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        s.last_quick_look = info["path"]
        msg = (f"Quick look saved in {info['seconds']:.0f} s ({info['frames']} frames"
               + (", built first" if info["built"] else "") + f"): {info['path']}")
        s.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_make_estimate_start(bpy.types.Operator):
    """Starts it as it is, with the time said above"""
    bl_idname = "fresing.make_estimate_start"
    bl_label = "Start"
    bl_options = {"INTERNAL"}

    token: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import estimate
        make = estimate.pending(self.token)
        if make is None:
            self.report({"WARNING"}, "This question is out of date: click the button again")
            return {"CANCELLED"}
        estimate.start(make)
        return {"FINISHED"}


class FRESING_OT_make_estimate_cancel(bpy.types.Operator):
    """Starts nothing: the picture or video stays as it is, and you can change its settings first"""
    bl_idname = "fresing.make_estimate_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        return {"CANCELLED"}


class FRESING_OT_make_smaller(bpy.types.Operator):
    """Makes it smaller and asks again with the new time: only a piece of the film (From – to), Draft quality, or
    half the size. The change is kept in the settings, so you can put it back there"""
    bl_idname = "fresing.make_smaller"
    bl_label = "Make it smaller"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    token: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    what: EnumProperty(items=[("PIECE", "Only a piece", ""), ("DRAFT", "Draft", ""), ("HALF", "Half size", "")],
                       default="DRAFT", options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import estimate
        make = estimate.pending(self.token)
        if make is None:
            self.report({"WARNING"}, "This question is out of date: click the button again")
            return {"CANCELLED"}
        words = estimate.smaller(context.scene, make, self.what)
        if words:
            context.scene.fresing.last_message = words
            self.report({"INFO"}, words)
        estimate.start(make, checked=False)          # the time again, with the change
        return {"FINISHED"}


CLASSES = (FRESING_OT_brand_save, FRESING_OT_brand_load, FRESING_OT_brand_delete, FRESING_MT_brand_kits,
           FRESING_OT_make_quick_look, FRESING_OT_make_estimate_start, FRESING_OT_make_estimate_cancel,
           FRESING_OT_make_smaller)
